"""Deterministic airport KPIs computed from data/airports.duckdb.

Every number the agent reports comes from here or from rank.py; the language
model never calculates anything itself.
"""

from __future__ import annotations

import duckdb
import numpy as np
import pandas as pd

from .db import Window, meta, window_from_latest

# Passenger service: scheduled (F) or non-scheduled (L) passenger/cargo flights
# flown by aircraft in passenger configuration (AIRCRAFT_CONFIG = 1).
PASSENGER_FLIGHT = "class in ('F', 'L') and aircraft_config = 1"
# Scheduled passenger service only: decides which airports are scored, so charter-only
# fields (e.g. Scottsdale) and business-jet airports don't enter the ranking.
SCHEDULED_PASSENGER = "class = 'F' and aircraft_config = 1"

# Growth from a tiny base is noise (553 -> 78K passengers is "422%/yr"); below this
# many passengers in the base year, growth is reported as missing ("new service").
MIN_GROWTH_BASE = 10_000

# Airports whose IATA code changed inside the data: old code -> current code (as OurAirports lists it).
# BTS keeps the old code for the months before the change, so without this map the airport's history
# splits in two and the old code joins no airport: Palm Beach (PBI, ~4M passengers, now DJT) vanished.
# tests/test_tools.py checks that no busy T-100 origin is left unmatched.
CODE_ALIASES = {"PBI": "DJT"}


def current_code(code: str) -> str:
    code = code.strip().upper()
    return CODE_ALIASES.get(code, code)


def source_codes(iata: str) -> list[str]:
    """Every code the raw data may use for this airport (current plus retired ones)."""
    iata = current_code(iata)
    return [iata, *(old for old, new in CODE_ALIASES.items() if new == iata)]


def _remap(col: str) -> str:
    """SQL expression mapping retired codes in col to current ones."""
    whens = " ".join(f"when '{old}' then '{new}'" for old, new in CODE_ALIASES.items())
    return f"case {col} {whens} else {col} end" if whens else col


# FAA hub sizes by share of total US enplanements.
HUB_THRESHOLDS = [(0.01, "large"), (0.0025, "medium"), (0.0005, "small"), (0.0, "nonhub")]

KPI_SQL = """
with t as (
    select * replace ({origin} as origin), year * 100 + month as ym from t100 where origin_country = 'US'
),
cur as (
    select origin as iata,
           sum(passengers)                                         as pax_12m,
           sum(seats)       filter (where {pf})                    as seats_12m,
           sum(passengers)  filter (where {pf})                    as pf_pax_12m,
           sum(passengers)  filter (where {sp})                    as sched_pax_12m,
           sum(departures_performed)                               as departures_12m,
           sum(departures_performed) filter (where {pf})           as pax_departures_12m,
           -- only rows where the carrier reports both, else completion exceeds 100%
           sum(departures_scheduled) filter (where class = 'F' and departures_scheduled > 0) as sched_f,
           sum(departures_performed) filter (where class = 'F' and departures_scheduled > 0) as perf_f,
           sum(freight) / 2000.0                                   as freight_tons_12m
    from t where ym between $start and $end group by 1
),
base as (
    select origin as iata, sum(passengers) as pax_base
    from t where ym between $base_start and $base_end group by 1
),
ot as (
    select {ot_iata} as iata,
           count(distinct year * 100 + month)       as ontime_months,
           sum(flights)                             as flights_reported,
           sum(dep_del15) / sum(flights)            as del15_rate,
           sum(cancelled) / sum(flights)            as cancel_rate,
           sum(cancelled_nas) / sum(flights)        as cancel_nas_rate,
           sum(taxi_out_sum) / sum(taxi_out_n)      as avg_taxi_out
    from ontime_monthly where year * 100 + month between $start and $end group by 1
)
select a.iata, a.icao, a.name, a.municipality as city, a.state, a.lat, a.lon,
       cur.*  exclude (iata),
       base.pax_base,
       r.runways, r.longest_runway_ft,
       ot.* exclude (iata),
       c.pop_2020 as catchment_pop_2020, c.pop_latest as catchment_pop, c.pop_latest_year
from cur
join airports a using (iata)
left join base using (iata)
left join runways r using (iata)
left join ot using (iata)
left join catchment c using (iata)
"""


def window(con: duckdb.DuckDBPyConnection) -> Window:
    return window_from_latest(meta(con)["t100_latest"])


def hub_size(share: float) -> str:
    for threshold, name in HUB_THRESHOLDS:
        if share >= threshold:
            return name
    return "nonhub"


def compute_kpis(con: duckdb.DuckDBPyConnection, min_passengers: int = 10_000,
                 min_growth_base: int = MIN_GROWTH_BASE) -> pd.DataFrame:
    """One row per US airport with at least min_passengers scheduled departing passengers in the window."""
    w = window(con)
    df = con.execute(KPI_SQL.format(pf=PASSENGER_FLIGHT, sp=SCHEDULED_PASSENGER,
                                    origin=_remap("origin"), ot_iata=_remap("iata")), {
        "start": w.start, "end": w.end, "base_start": w.base_start, "base_end": w.base_end,
    }).df()

    total = df.pax_12m.sum()
    df["pax_share"] = df.pax_12m / total
    df = df[df.sched_pax_12m.fillna(0) >= min_passengers].copy()
    df["hub"] = df.pax_share.map(hub_size)

    df["load_factor"] = df.pf_pax_12m / df.seats_12m.replace(0, np.nan)
    ok_base = df.pax_base >= min_growth_base
    df["new_service"] = ~ok_base  # too little traffic 3 years ago for a meaningful growth rate
    df["pax_cagr_3y"] = np.where(ok_base, (df.pax_12m / df.pax_base) ** (1 / 3) - 1, np.nan)
    # Absolute growth: passengers added over 3 years. Compared nationally, so a hub adding
    # millions counts for more than a small field adding thousands at the same rate.
    df["added_pax_3y"] = np.where(ok_base, df.pax_12m - df.pax_base, np.nan)
    # Extra sections can push flown above scheduled; cap at 100%.
    df["completion_rate"] = (df.perf_f / df.sched_f.replace(0, np.nan)).clip(upper=1)
    # Airline operations only (T-100 departures x 2 for arrivals); excludes general aviation.
    df["ops_per_runway"] = 2 * df.departures_12m / df.runways.replace(0, np.nan)
    df["catchment_growth"] = df.catchment_pop / df.catchment_pop_2020.replace(0, np.nan) - 1
    df["log_pax"] = np.log10(df.pax_12m)
    df.attrs["window"] = w
    return df.sort_values("pax_12m", ascending=False).reset_index(drop=True)


def unmatched_origins(con: duckdb.DuckDBPyConnection, min_passengers: int = 10_000) -> pd.DataFrame:
    """US T-100 origins with min_passengers+ scheduled passengers in the window that join no airport.
    Should be empty; a new entry usually means an airport changed its code (add it to CODE_ALIASES)."""
    w = window(con)
    return con.execute(f"""
        select {_remap('origin')} as iata, sum(passengers) filter (where {SCHEDULED_PASSENGER}) as sched_pax
        from t100 where origin_country = 'US' and year * 100 + month between $start and $end
          and {_remap('origin')} not in (select iata from airports where iata is not null)
        group by 1 having sched_pax >= $min order by 2 desc
    """, {"start": w.start, "end": w.end, "min": min_passengers}).df()


def long_haul_share(con: duckdb.DuckDBPyConnection, iata: str, threshold_mi: int = 3000) -> dict:
    """Share of departures from iata flying at least threshold_mi, all flights vs passenger flights."""
    w = window(con)
    codes = source_codes(iata)
    row = con.execute(f"""
        select sum(departures_performed)                                              as deps,
               sum(departures_performed) filter (where distance >= $t)                as lh,
               sum(departures_performed) filter (where {PASSENGER_FLIGHT})            as p_deps,
               sum(departures_performed) filter (where {PASSENGER_FLIGHT} and distance >= $t) as p_lh,
               sum(departures_performed) filter (where class in ('G', 'P'))           as cargo_deps,
               sum(passengers)                                                        as pax,
               sum(passengers) filter (where distance >= $t)                          as lh_pax
        from t100 where list_contains($codes, origin) and year * 100 + month between $start and $end
    """, {"t": threshold_mi, "codes": codes, "start": w.start, "end": w.end}).fetchone()
    deps, lh, p_deps, p_lh, cargo, pax, lh_pax = (x or 0 for x in row)
    top = con.execute(f"""
        select {_remap('dest')} as dest, sum(departures_performed)::int as departures, max(distance)::int as miles,
               sum(passengers)::int as passengers
        from t100 where list_contains($codes, origin) and distance >= $t and year * 100 + month between $start and $end
        group by 1 order by 2 desc limit 5
    """, {"t": threshold_mi, "codes": codes, "start": w.start, "end": w.end}).df()
    return {
        "airport": codes[0],
        "threshold_miles": threshold_mi,
        "departures_all": int(deps),
        "long_haul_share_all_flights": lh / deps if deps else None,
        "departures_passenger": int(p_deps),
        "long_haul_share_passenger_flights": p_lh / p_deps if p_deps else None,
        "long_haul_share_of_passengers": lh_pax / pax if pax else None,
        "all_cargo_departures": int(cargo),
        "top_long_haul_destinations": top.to_dict("records"),
        "period": w.label,
    }


def full_routes(con: duckdb.DuckDBPyConnection, iata: str, min_departures: int = 100, limit: int = 8) -> pd.DataFrame:
    """Busiest routes from iata ranked by load factor: where planes are fullest."""
    w = window(con)
    return con.execute(f"""
        select {_remap('dest')} as dest, sum(departures_performed)::int as departures, sum(seats)::int as seats,
               sum(passengers)::int as passengers, sum(passengers) / sum(seats) as load_factor
        from t100
        where list_contains($codes, origin) and {PASSENGER_FLIGHT} and year * 100 + month between $start and $end
        group by 1 having sum(departures_performed) >= $min and sum(seats) > 0
        order by load_factor desc limit $limit
    """, {"codes": source_codes(iata), "start": w.start, "end": w.end, "min": min_departures, "limit": limit}).df()
