"""The tools the language model can call. Each returns plain JSON:

    {"data": ..., "source": [...], "as_of": "...", "caveats": [...]}

so the model always has the provenance it must quote. All numbers come from
scoring/ (deterministic); the model only chooses tools and explains results.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any, Callable

import numpy as np
import pandas as pd

from scoring.db import default_connection, meta
from scoring.kpis import compute_kpis, full_routes, long_haul_share as _long_haul
from scoring.rank import KPIS, load_config, rank_subset, score_airports, sensitivity_note

from .live import airport_status

SRC_T100 = "BTS T-100 Segment, all carriers (transtats.bts.gov)"
SRC_ONTIME = "BTS Reporting Carrier On-Time Performance (transtats.bts.gov)"
SRC_OURAIRPORTS = "OurAirports airports and runways (ourairports.com)"
SRC_CENSUS = "US Census county population estimates (census.gov)"
SRC_FAA = "FAA NAS Status, live (nasstatus.faa.gov)"
ALL_SOURCES = [SRC_T100, SRC_ONTIME, SRC_OURAIRPORTS, SRC_CENSUS]

# Census divisions plus common names analysts use.
REGIONS = {
    "new england": ["ME", "NH", "VT", "MA", "RI", "CT"],
    "mid-atlantic": ["NY", "NJ", "PA"],
    "middle atlantic": ["NY", "NJ", "PA"],
    "south atlantic": ["DE", "MD", "DC", "VA", "WV", "NC", "SC", "GA", "FL"],
    "southeast": ["VA", "NC", "SC", "GA", "FL", "AL", "MS", "TN", "KY"],
    "midwest": ["OH", "IN", "IL", "MI", "WI", "MN", "IA", "MO", "ND", "SD", "NE", "KS"],
    "southwest": ["AZ", "NM", "TX", "OK"],
    "mountain": ["MT", "ID", "WY", "CO", "NM", "AZ", "UT", "NV"],
    "west coast": ["CA", "OR", "WA"],
    "pacific": ["CA", "OR", "WA", "AK", "HI"],
    "pacific northwest": ["OR", "WA", "ID"],
    "texas": ["TX"],
    "california": ["CA"],
    "florida": ["FL"],
}

# City nicknames that don't match an airport's municipality name.
ALIASES = {
    "la": ["LAX"], "los angeles": ["LAX", "BUR", "LGB", "ONT", "SNA"],
    "nyc": ["JFK", "LGA", "EWR"], "new york": ["JFK", "LGA", "EWR"],
    "sf": ["SFO"], "bay area": ["SFO", "OAK", "SJC"], "dc": ["DCA", "IAD", "BWI"],
    "washington dc": ["DCA", "IAD", "BWI"], "chicago": ["ORD", "MDW"],
    "orange county": ["SNA"], "santa ana": ["SNA"], "anchorage": ["ANC"],
}

STATE_NAMES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA", "colorado": "CO",
    "connecticut": "CT", "delaware": "DE", "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID",
    "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY", "louisiana": "LA",
    "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI", "minnesota": "MN",
    "mississippi": "MS", "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york state": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR",
    "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC", "south dakota": "SD",
    "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT", "virginia": "VA", "washington": "WA",
    "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY", "puerto rico": "PR",
}

ROW_COLS = [
    "iata", "name", "city", "state", "hub", "rank", "score", "tier_rank", "confidence",
    "pax_12m", "pax_cagr_3y", "added_pax_3y", "new_service", "load_factor", "avg_taxi_out", "del15_rate", "cancel_rate",
    "cancel_nas_rate", "ops_per_runway", "runways", "completion_rate", "catchment_growth", "penalty", "penalty_reason",
    *[f"pct_{k}" for k in KPIS], "missing_kpis",
]

UNIT_NOTES = {
    "pax_12m": "departing passengers, last 12 months",
    "pax_cagr_3y": "compound annual growth of departing passengers over 3 years (0.05 = 5%/yr); "
                   "null when new_service is true (under 10,000 passengers 3 years ago)",
    "added_pax_3y": "departing passengers added vs 3 years ago (absolute); part of demand_growth, compared nationally",
    "load_factor": "share of seats filled on passenger flights (0.85 = 85%)",
    "avg_taxi_out": "average minutes from gate to takeoff",
    "del15_rate": "share of departures 15+ minutes late",
    "cancel_rate": "share of departures cancelled, any cause (incl. weather); shown, not scored",
    "cancel_nas_rate": "share of departures cancelled for airport/airspace (NAS) reasons; used in congestion",
    "ops_per_runway": "airline takeoffs + landings per open runway per year (excludes general aviation)",
    "catchment_growth": "population change within 60 miles since 2020 (0.03 = +3%)",
    "*_percentile_vs_peers": "percentile rank 0-100 vs peer group (same FAA hub size), NOT a percentage of anything; "
                             "write it as e.g. '89th percentile'. scale_percentile is vs all US airports",
    "us_rank_within_hub_tier_1_is_best": "position among all scored US airports of the same hub tier, 1 = best",
    "rank_in_this_answer_within_tier": "position in this result within its hub tier, 1 = best",
    "score": "Investment Opportunity Score 0-100 = weighted percentiles minus feasibility penalty. Relative to "
             "hub-size peers: only compare scores within the same hub tier, never across tiers",
}


# ---------- helpers ----------

def _clean(x: Any) -> Any:
    """Make numpy/pandas values JSON-safe; round floats; NaN -> None."""
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return [_clean(v) for v in x.tolist()]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        f = float(x)
        return None if math.isnan(f) or math.isinf(f) else round(f, 4)
    if x is pd.NA or x is pd.NaT:
        return None
    return x


def _envelope(data: Any, sources: list[str], caveats: list[str] | None = None, **extra) -> dict:
    return _clean({"data": data, "source": sources, "as_of": _as_of(), "caveats": caveats or [], **extra})


def _as_of() -> str:
    w = _kpis().attrs["window"]
    m = meta(default_connection())
    return (f"T-100 {w.label} (growth vs {w.base_label}); on-time {m.get('ontime_first')} to "
            f"{m.get('ontime_latest')}; Census {m.get('census_latest_year')}")


@lru_cache(maxsize=1)
def _kpis() -> pd.DataFrame:
    return compute_kpis(default_connection(), load_config().min_passengers)


@lru_cache(maxsize=16)
def _scored(weights_key: tuple | None = None) -> pd.DataFrame:
    weights = dict(weights_key) if weights_key else None
    return score_airports(default_connection(), weights=weights, kpis=_kpis())


def _rename(key: str) -> str:
    """Field names the model can't misread: percentiles are not percentages, rank is not a percentile."""
    if key.startswith("pct_"):
        return f"{key[4:]}_percentile_vs_peers"
    return {"tier_rank": "us_rank_within_hub_tier_1_is_best",
            "rank": "rank_in_this_answer_within_tier"}.get(key, key)


def _rows(df: pd.DataFrame) -> list[dict]:
    recs = df[[c for c in ROW_COLS if c in df.columns]].to_dict("records")
    return [{_rename(k): v for k, v in r.items()} for r in recs]


def _resolve(codes: list[str]) -> tuple[list[str], list[str]]:
    """Split codes into scored airports and unknown codes."""
    known = set(_scored().iata)
    codes = [c.strip().upper() for c in codes]
    return [c for c in codes if c in known], [c for c in codes if c not in known]


def _states_for(region: str) -> list[str] | None:
    r = region.strip().lower()
    if r in REGIONS:
        return REGIONS[r]
    if r in STATE_NAMES:
        return [STATE_NAMES[r]]
    if len(r) == 2 and r.upper() in set(_scored().state):
        return [r.upper()]
    return None


# ---------- tools ----------

def find_airports(query: str) -> dict:
    """Find scored US airports by region (e.g. 'New England'), state, city, airport name or code."""
    s = _scored()
    q = query.strip().lower()
    states = None if q in ALIASES else _states_for(q)  # "LA" means Los Angeles, not Louisiana
    if q in ALIASES:
        hits = s[s.iata.isin(ALIASES[q])]
        how = f"alias '{query}' -> {', '.join(ALIASES[q])}"
    elif states:
        hits = s[s.state.isin(states)]
        how = f"region/state filter: {', '.join(states)}"
    else:
        mask = (s.iata.str.lower() == q) | s.city.str.lower().str.contains(q, na=False) | \
               s.name.str.lower().str.contains(q, na=False) | (s.icao.str.lower() == q)
        hits = s[mask]
        how = "matched code, city or airport name"
    hits = hits.sort_values("pax_12m", ascending=False)
    data = hits[["iata", "name", "city", "state", "hub", "pax_12m", "score"]].to_dict("records")
    caveats = [f"Search: {how}.", "Only airports with 10,000+ scheduled departing passengers a year are included "
                                  "(charter-only and business-jet airports are not scored)."]
    if not data:
        caveats.append("No match. Try a state, a region name, or an IATA code.")
    return _envelope(data, [SRC_OURAIRPORTS, SRC_T100], caveats, regions_available=sorted(REGIONS))


def get_airport_profile(iata: str) -> dict:
    """All KPIs, percentiles, score and confidence for one airport."""
    s = _scored()
    row = s[s.iata == iata.strip().upper()]
    if row.empty:
        return _envelope(None, [], [f"{iata} is not a scored US airport (needs 10,000+ scheduled departing passengers)."])
    r = _rows(row)[0]
    peers = int((s.hub == r["hub"]).sum())
    return _envelope(r, ALL_SOURCES, _caveats_for(row.iloc[0]), peer_group=f"{r['hub']} hubs ({peers} airports)",
                     units=UNIT_NOTES)


def rank_airports(airports: list[str] | None = None, region: str | None = None,
                  weights: dict[str, float] | None = None, hub: str | None = None, top_n: int = 5) -> dict:
    """Rank airports by Investment Opportunity Score within each FAA hub tier (large, medium, small; nonhub
    only if asked for or listed), optionally within a region or list, with custom weights. top_n is per tier."""
    key = tuple(sorted((k, float(v)) for k, v in weights.items())) if weights else None
    try:
        s = _scored(key)
    except ValueError as e:
        return _envelope(None, [], [str(e)])
    caveats = []
    if airports:
        codes, unknown = _resolve(airports)
        if unknown:
            caveats.append(f"Not scored (unknown or under 10,000 scheduled passengers): {', '.join(unknown)}.")
    elif region:
        states = _states_for(region)
        if not states:
            return _envelope(None, [], [f"Unknown region '{region}'. Known: {', '.join(sorted(REGIONS))}, or a state."])
        codes = s[s.state.isin(states)].iata.tolist()
        caveats.append(f"'{region}' = {', '.join(states)}.")
    else:
        codes = s.iata.tolist()
    if hub:
        codes = s[s.iata.isin(codes) & (s.hub == hub.lower())].iata.tolist()
    elif not airports:
        # Nonhubs (<0.05% of US passengers) are a different investment; leave them out unless asked.
        hubs = s[s.iata.isin(codes) & (s.hub != "nonhub")].iata.tolist()
        if hubs:
            if len(hubs) < len(codes):
                caveats.append(f"{len(codes) - len(hubs)} nonhub airports left out (under 0.05% of US passengers); "
                               "ask with hub='nonhub' to rank them.")
            codes = hubs
    sub = rank_subset(s, codes)
    caveats.append("Ranked within FAA hub tiers (large, medium, small, nonhub). Scores are relative to hub-size "
                   "peers, so compare them only within a tier; pax_12m and added_pax_3y show absolute size.")
    note = sensitivity_note(sub)
    if note:
        caveats.append(note)
    if weights:
        caveats.append(f"Custom weights used: {dict(key)}.")
    top = sub[sub["rank"] <= max(1, int(top_n))]
    data = [{**r, "alt_ranks": {c[5:]: int(top.loc[i, c]) for c in top.columns if c.startswith("rank_")}}
            for i, r in zip(top.index, _rows(top))]
    return _envelope(data, ALL_SOURCES, caveats, weights=s.attrs["weights"], total_ranked=len(sub),
                     per_tier=sub.hub.value_counts().to_dict(), units=UNIT_NOTES)


def compare_airports(airports: list[str]) -> dict:
    """Side-by-side KPIs for 2-6 airports, including congestion detail."""
    codes, unknown = _resolve(airports)
    s = _scored()
    sub = s[s.iata.isin(codes)].set_index("iata").loc[codes].reset_index()
    caveats = [f"Not scored: {', '.join(unknown)}."] if unknown else []
    for _, r in sub.iterrows():
        caveats += _caveats_for(r)
    caveats.append("Congestion compares each airport with its own hub-size peers; raw values are comparable directly.")
    return _envelope(_rows(sub), ALL_SOURCES, caveats, units=UNIT_NOTES)


def long_haul_share(iata: str, threshold_miles: int = 3000) -> dict:
    """Share of departures that are long-haul (default 3,000+ miles), split passenger vs all incl. cargo."""
    d = _long_haul(default_connection(), iata, int(threshold_miles))
    alt = _long_haul(default_connection(), iata, 2500 if threshold_miles != 2500 else 3000)
    d["same_at_other_threshold"] = {
        "threshold_miles": alt["threshold_miles"],
        "long_haul_share_all_flights": alt["long_haul_share_all_flights"],
        "long_haul_share_passenger_flights": alt["long_haul_share_passenger_flights"],
    }
    caveats = [
        f"Long-haul defined as a flight segment of {threshold_miles}+ miles (an assumption; no single industry standard).",
        "Counts flight segments departing this airport, domestic and international, all carriers.",
        "'All flights' includes all-cargo freighters; 'passenger flights' are passenger-configured aircraft only.",
    ]
    return _envelope(d, [SRC_T100], caveats)


def unmet_demand(iata: str, target_load_factor: float = 0.80) -> dict:
    """Signals of demand exceeding capacity: load factor, fullest routes, delays, cancellations, seat gap."""
    s = _scored()
    row = s[s.iata == iata.strip().upper()]
    if row.empty:
        return _envelope(None, [], [f"{iata} is not a scored US airport."])
    r = row.iloc[0]
    routes = full_routes(default_connection(), r.iata)
    seats_needed = max(0.0, r.pf_pax_12m / target_load_factor - r.seats_12m) if pd.notna(r.seats_12m) else None
    data = {
        "airport": r.iata,
        "load_factor": r.load_factor,
        "load_factor_percentile_vs_peers": r.pct_capacity_utilization,  # already in the safe naming
        "seats_12m": r.seats_12m,
        "passengers_12m": r.pf_pax_12m,
        "extra_seats_needed_for_target_load_factor": seats_needed,
        "target_load_factor": target_load_factor,
        "completion_rate_scheduled_flights": r.completion_rate,
        "del15_rate": r.del15_rate,
        "cancel_rate": r.cancel_rate,
        "cancel_rate_airspace_system": r.get("cancel_nas_rate"),
        "avg_taxi_out_min": r.avg_taxi_out,
        "ops_per_runway": r.ops_per_runway,
        "runways": r.runways,
        "congestion_percentile_vs_peers": r.pct_congestion,
        "pax_cagr_3y": r.pax_cagr_3y,
        "fullest_routes": routes.to_dict("records"),
    }
    caveats = [
        "Unmet demand is not observed directly; these are proxies. High load factors, delays and "
        "airspace-system cancellations suggest demand is constrained by capacity.",
        f"Seat gap = seats needed to bring load factor down to {target_load_factor:.0%}, a common comfort "
        "target (assumption). It is an order-of-magnitude indicator, not a forecast.",
        "Reasons such as runway layout, weather or slot rules are background knowledge, not computed here.",
        *_caveats_for(r),
    ]
    return _envelope(data, ALL_SOURCES, caveats)


def live_status(iata: str) -> dict:
    """Current FAA delays, ground stops and closures for an airport (live, not historical)."""
    d = airport_status(iata)
    caveats = ["Live snapshot of this moment; says nothing about typical conditions."]
    if d.get("events"):
        caveats.append("Closure notices (NOTAMs) can be routine, e.g. nightly curfews or limits on private aircraft.")
    return _clean({"data": d, "source": [SRC_FAA], "as_of": d.get("updated", "now"), "caveats": caveats})


def explain_methodology() -> dict:
    """How the Investment Opportunity Score is built: KPIs, weights, peer groups, penalties, confidence."""
    cfg = load_config()
    data = {
        "goal": "Find airports where adding terminal/flight capacity is most likely to pay off: strong, "
                "growing demand pressing against limited capacity.",
        "kpis": {
            "demand_growth": "Mean of two percentiles: 3-year CAGR of departing passengers vs hub-size peers, and "
                             "passengers added over 3 years vs all US airports (T-100). Not rated when the base "
                             "year had under 10,000 passengers.",
            "congestion": "Mean percentile of avg taxi-out, % departures 15+ min late, NAS (airport/airspace) "
                          "cancellation rate (BTS on-time; weather and airline cancellations excluded) and "
                          "airline ops per runway.",
            "capacity_utilization": "Load factor: passengers / seats on passenger flights.",
            "scale": "log10 of annual departing passengers, compared nationally.",
            "catchment_growth": "Population change within 60 miles since 2020 (Census county estimates).",
        },
        "weights": cfg.weights,
        "alternative_weightings": cfg.alternatives,
        "peer_group": "Percentiles within FAA hub size (large/medium/small/nonhub by share of US passengers); "
                      "scale and passengers added are national. Rankings are made within each hub tier, because "
                      "a peer-relative score of a nonhub is not comparable with a large hub's.",
        "universe": "US airports with 10,000+ scheduled departing passengers a year (charter-only and "
                    "business-jet airports excluded). Nonhubs are left out of rankings unless asked for.",
        "missing_data": "A missing KPI is left out and the remaining weights re-normalised (not counted as zero).",
        "feasibility_penalties": cfg.penalties,
        "confidence": "high = all KPIs present and 10+ months of on-time data; medium = one KPI missing "
                      "or fewer on-time months; low = two or more missing.",
        "out_of_scope": ["construction cost", "airport revenue / financials", "airline lease terms",
                         "FAA forecasts", "gate counts"],
    }
    return _envelope(data, ALL_SOURCES, ["Weights and penalties are judgment calls; the analyst can change weights."])


def _caveats_for(r: pd.Series) -> list[str]:
    out = []
    if isinstance(r.get("penalty_reason"), str) and r.get("penalty"):
        out.append(f"{r.iata}: feasibility penalty -{r.penalty:g} ({r.penalty_reason}) [curated assumption].")
    if pd.isna(r.get("ontime_months")):
        out.append(f"{r.iata}: no BTS on-time data (small carriers only); congestion uses runway use alone.")
    if bool(r.get("new_service", False)):
        out.append(f"{r.iata}: under 10,000 passengers 3 years ago, so growth is not rated (new or returning service).")
    if r.get("missing_kpis"):
        out.append(f"{r.iata}: missing KPIs {', '.join(r.missing_kpis)}; confidence {r.confidence}.")
    return out


# ---------- registry and JSON schemas (provider-neutral) ----------

TOOLS: dict[str, Callable[..., dict]] = {f.__name__: f for f in [
    find_airports, get_airport_profile, rank_airports, compare_airports,
    long_haul_share, unmet_demand, live_status, explain_methodology,
]}

_CODE = {"type": "string", "description": "IATA airport code, e.g. SFO"}
_CODES = {"type": "array", "items": {"type": "string"}, "description": "IATA codes, e.g. ['LAX', 'SNA']"}

SCHEMAS: list[dict] = [
    {"name": "find_airports", "description": find_airports.__doc__,
     "parameters": {"type": "object", "properties": {
         "query": {"type": "string", "description": "Region (e.g. 'New England'), state, city, airport name or code"}},
         "required": ["query"]}},
    {"name": "get_airport_profile", "description": get_airport_profile.__doc__,
     "parameters": {"type": "object", "properties": {"iata": _CODE}, "required": ["iata"]}},
    {"name": "rank_airports", "description": rank_airports.__doc__ + " Use for 'best candidates' questions.",
     "parameters": {"type": "object", "properties": {
         "airports": _CODES,
         "region": {"type": "string", "description": "Region or state name, e.g. 'New England', 'Texas'"},
         "weights": {"type": "object", "description": "Optional KPI weights (any scale)",
                     "properties": {k: {"type": "number"} for k in KPIS}},
         "hub": {"type": "string", "enum": ["large", "medium", "small", "nonhub"]},
         "top_n": {"type": "integer", "description": "How many to return per hub tier (default 5)"}}}},
    {"name": "compare_airports", "description": compare_airports.__doc__,
     "parameters": {"type": "object", "properties": {"airports": _CODES}, "required": ["airports"]}},
    {"name": "long_haul_share", "description": long_haul_share.__doc__,
     "parameters": {"type": "object", "properties": {
         "iata": _CODE, "threshold_miles": {"type": "integer", "description": "Default 3000"}},
         "required": ["iata"]}},
    {"name": "unmet_demand", "description": unmet_demand.__doc__,
     "parameters": {"type": "object", "properties": {
         "iata": _CODE, "target_load_factor": {"type": "number", "description": "Default 0.80"}},
         "required": ["iata"]}},
    {"name": "live_status", "description": live_status.__doc__,
     "parameters": {"type": "object", "properties": {"iata": _CODE}, "required": ["iata"]}},
    {"name": "explain_methodology", "description": explain_methodology.__doc__,
     "parameters": {"type": "object", "properties": {}}},
]


def call_tool(name: str, args: dict | None) -> dict:
    """Run a tool by name; errors come back as data so the model can recover."""
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"unknown tool {name}", "available": sorted(TOOLS)}
    try:
        return fn(**(args or {}))
    except TypeError as e:
        return {"error": f"bad arguments for {name}: {e}"}
    except Exception as e:  # surface, don't crash the chat
        return {"error": f"{name} failed: {type(e).__name__}: {e}"}
