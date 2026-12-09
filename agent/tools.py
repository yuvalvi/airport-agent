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
from scoring.kpis import CODE_ALIASES, compute_kpis, current_code, full_routes, long_haul_share as _long_haul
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
    "added_pax_3y": "departing passengers added vs 3 years ago (absolute); part of demand_growth (percentile vs peers)",
    "load_factor": "share of seats filled on passenger flights (0.85 = 85%)",
    "avg_taxi_out": "average minutes from gate to takeoff",
    "del15_rate": "share of departures 15+ minutes late",
    "cancel_rate": "share of departures cancelled, any cause (incl. weather); shown, not scored",
    "cancel_nas_rate": "share of departures cancelled for airport/airspace (NAS) reasons; used in congestion",
    "ops_per_runway": "airline takeoffs + landings per open runway per year (excludes general aviation)",
    "catchment_growth": "population change within 60 miles since 2020 (0.03 = +3%)",
    "*_percentile_vs_peers": "percentile rank 0-100 vs peer group (same FAA hub size), NOT a percentage of anything; "
                             "write it as e.g. '89th percentile'. Every percentile, scale included, is vs the same hub tier",
    "us_rank_in_tier": "position among ALL scored US airports of the same hub tier, e.g. '10 of 30 US large hubs' "
                       "(1 = best). Quote it as written",
    "position_in_this_list": "position in THIS result within its hub tier only (1 = first listed); not a US rank",
    "score": "Investment Opportunity Score 0-100 = weighted percentiles minus feasibility penalty. Relative to "
             "hub-size peers: only compare scores within the same hub tier, never across tiers. For a choice across "
             "tiers use shortlist_across_tiers",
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
    return {"tier_rank": "us_rank_in_tier", "rank": "position_in_this_list"}.get(key, key)


def _rows(df: pd.DataFrame, cols: list[str] | None = None) -> list[dict]:
    recs = df[[c for c in (cols or ROW_COLS) if c in df.columns]].to_dict("records")
    sizes = _scored().hub.value_counts()
    for r in recs:  # "10 of 30 US large hubs": a bare 10 gets relabelled; text with its tier size doesn't
        if "tier_rank" in r:
            r["tier_rank"] = f"{int(r['tier_rank'])} of {int(sizes[r['hub']])} US {r['hub']} hubs"
    return [{_rename(k): v for k, v in r.items()} for r in recs]


def _resolve(codes: list[str]) -> tuple[list[str], list[str]]:
    """Split codes into scored airports and unknown codes."""
    known = set(_scored().iata)
    codes = [current_code(c) for c in codes]
    return [c for c in codes if c in known], [c for c in codes if c not in known]


def _renamed(*codes: str) -> list[str]:
    """Caveats for retired codes the user typed (e.g. PBI, now DJT)."""
    return [f"{c.strip().upper()} is now coded {CODE_ALIASES[c.strip().upper()]}; data under both codes is combined."
            for c in codes if c.strip().upper() in CODE_ALIASES]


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
        mask = (s.iata == current_code(q)) | s.city.str.lower().str.contains(q, na=False) | \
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
    row = s[s.iata == current_code(iata)]
    if row.empty:
        return _envelope(None, [], [f"{iata} is not a scored US airport (needs 10,000+ scheduled departing passengers)."])
    r = _rows(row)[0]
    peers = int((s.hub == r["hub"]).sum())
    return _envelope(r, ALL_SOURCES, _renamed(iata) + _caveats_for(row.iloc[0]), peer_group=f"{r['hub']} hubs ({peers} airports)",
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
        caveats += _renamed(*airports)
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
                   "peers, so compare them only within a tier; pax_12m and added_pax_3y show absolute size. "
                   "To choose one airport across tiers, use shortlist_across_tiers.")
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


CROSS_TIER_MEASURES = {
    "added_pax_3y": "passengers added over the last 3 years (demand a renovation must absorb)",
    "seat_gap": "extra seats a year needed to bring load factor down to 80% (demand the current schedule turns away)",
    "pax_12m": "departing passengers in the last 12 months (size of the airport)",
}


def shortlist_across_tiers(airports: list[str] | None = None, region: str | None = None,
                           per_tier: int = 3, measure: str = "added_pax_3y") -> dict:
    """Pick ONE airport across hub tiers ('if we fund only one', 'Boston or Bradley?'). Scores are only
    comparable within a tier, so: (1) keep the top per_tier airports of each tier by score, the strongest
    for their size; (2) order that shortlist by an absolute measure that IS comparable across tiers
    (default passengers added over 3 years). Also reports the pick under the other measures."""
    if measure not in CROSS_TIER_MEASURES:
        return _envelope(None, [], [f"Unknown measure '{measure}'. Use one of {sorted(CROSS_TIER_MEASURES)}."])
    s = _scored()
    caveats: list[str] = []
    if airports:
        codes, unknown = _resolve(airports)
        caveats += _renamed(*airports)
        if unknown:
            caveats.append(f"Not scored (unknown or under 10,000 scheduled passengers): {', '.join(unknown)}.")
    elif region:
        states = _states_for(region)
        if not states:
            return _envelope(None, [], [f"Unknown region '{region}'. Known: {', '.join(sorted(REGIONS))}, or a state."])
        in_region = s[s.state.isin(states)]
        hubs = in_region[in_region.hub != "nonhub"]
        codes = (hubs if len(hubs) else in_region).iata.tolist()  # nonhubs only when they are all there is
        caveats.append(f"'{region}' = {', '.join(states)}; " + ("nonhubs left out." if len(hubs) else
                       "it has only nonhub airports, so they are shortlisted."))
    else:
        codes = s[s.hub != "nonhub"].iata.tolist()
        caveats.append("All US large, medium and small hubs; nonhubs left out.")
    sub = rank_subset(s, codes, alternatives=[])
    if not airports:  # listed airports are all candidates; otherwise only each tier's leaders
        sub = sub[sub["rank"] <= max(1, int(per_tier))]
    if sub.empty:
        return _envelope(None, [], caveats + ["No scored airports to shortlist."])
    sub = sub.assign(seat_gap=(sub.pf_pax_12m / 0.80 - sub.seats_12m).clip(lower=0))
    for m in CROSS_TIER_MEASURES:
        sub[f"shortlist_rank_by_{m}"] = sub[m].rank(ascending=False, method="min", na_option="bottom").astype(int)
    sub = sub.sort_values(f"shortlist_rank_by_{measure}")
    picks = {m: sub.sort_values(f"shortlist_rank_by_{m}").iata.iloc[0] for m in CROSS_TIER_MEASURES}
    # No score here: scores are not comparable across tiers, so the shortlist shows the tier rank instead.
    cols = ["iata", "name", "state", "hub", "tier_rank", "pax_12m", "added_pax_3y", "seat_gap",
            "pax_cagr_3y", "load_factor", "confidence", "new_service", "penalty",
            *[f"shortlist_rank_by_{m}" for m in CROSS_TIER_MEASURES]]
    rows = _rows(sub, cols)
    data = {
        "pick": picks[measure],
        "rule": (f"Shortlist = top {per_tier} of each hub tier by score (strongest for their size)"
                 if not airports else "Shortlist = the airports asked about")
                + f"; ordered by {CROSS_TIER_MEASURES[measure]}.",
        "measure": measure,
        "pick_by_measure": picks,
        "same_pick_under_every_measure": len(set(picks.values())) == 1,
        "scope_note": f"Ranks and picks are within this shortlist of {len(sub)} airports, not among all US airports; "
                      "an airport outside the shortlist may be larger or growing faster.",
        "candidates": rows,
    }
    caveats += [
        "Assumption: the score says how strong an airport is FOR ITS SIZE and is not compared across tiers; "
        "the absolute measure then sizes the opportunity. Choosing the measure is a judgment call: "
        + "; ".join(f"{k} = {v}" for k, v in CROSS_TIER_MEASURES.items()) + ".",
        "T-100 counts every boarding, so connecting hubs (e.g. DFW, ATL) include connecting passengers, "
        "which need different terminal capacity than local passengers.",
        "Seat gap is an order-of-magnitude indicator (assumes an 80% target load factor), not a forecast.",
        f"Passengers added are measured against {_kpis().attrs['window'].base_label}, when some airports were "
        "still recovering from the pandemic; part of a large gain may be recovery rather than new demand.",
        "The pick is size-led by design: among each tier's leaders, the biggest absolute opportunity wins, "
        "which is usually the large hub.",
    ]
    if any(r["new_service"] for r in rows):
        caveats.append("New-service airports have no 3-year growth figure, so they sort last by passengers added.")
    return _envelope(data, ALL_SOURCES, caveats, units=UNIT_NOTES)


def compare_airports(airports: list[str]) -> dict:
    """Side-by-side KPIs for 2-6 airports, including congestion detail."""
    codes, unknown = _resolve(airports)
    s = _scored()
    sub = s[s.iata.isin(codes)].set_index("iata").loc[codes].reset_index()
    caveats = ([f"Not scored: {', '.join(unknown)}."] if unknown else []) + _renamed(*airports)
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
        *_renamed(iata),
    ]
    return _envelope(d, [SRC_T100], caveats)


def unmet_demand(iata: str, target_load_factor: float = 0.80) -> dict:
    """Signals of demand exceeding capacity: load factor, fullest routes, delays, cancellations, seat gap."""
    s = _scored()
    row = s[s.iata == current_code(iata)]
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
        *_renamed(iata), *_caveats_for(r),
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
                             "passengers added over 3 years vs hub-size peers (T-100). Not rated when the base "
                             "year had under 10,000 passengers.",
            "congestion": "Mean percentile of avg taxi-out, % departures 15+ min late, NAS (airport/airspace) "
                          "cancellation rate (BTS on-time; weather and airline cancellations excluded) and "
                          "airline ops per runway.",
            "capacity_utilization": "Load factor: passengers / seats on passenger flights.",
            "scale": "log10 of annual departing passengers, vs hub-size peers.",
            "catchment_growth": "Population change within 60 miles since 2020 (Census county estimates).",
        },
        "weights": cfg.weights,
        "alternative_weightings": cfg.alternatives,
        "peer_group": "Percentiles within FAA hub size (large/medium/small/nonhub by share of US passengers); "
                      "Rankings are made within each hub tier, because a peer-relative score of a nonhub is not "
                      "comparable with a large hub's.",
        "choosing_across_tiers": "shortlist_across_tiers: the top airports of each tier by score, ordered by an "
                                 "absolute measure (passengers added over 3 years by default; seat gap or "
                                 "passengers as alternatives).",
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
    find_airports, get_airport_profile, rank_airports, shortlist_across_tiers, compare_airports,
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
    {"name": "shortlist_across_tiers", "description": shortlist_across_tiers.__doc__,
     "parameters": {"type": "object", "properties": {
         "airports": _CODES,
         "region": {"type": "string", "description": "Region or state name; omit for all US hubs"},
         "per_tier": {"type": "integer", "description": "Tier leaders to shortlist per tier (default 3)"},
         "measure": {"type": "string", "enum": list(CROSS_TIER_MEASURES),
                     "description": "Absolute measure to order the shortlist (default added_pax_3y)"}}}},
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
