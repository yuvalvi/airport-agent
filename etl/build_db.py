"""Turn the raw downloads in data/raw/ into clean tables in data/airports.duckdb.

Run from the repo root after etl.download:  uv run python -m etl.build_db

Tables
  airports          US airports with an IATA code that appear in T-100 (OurAirports)
  runways           open runway count and longest runway per airport
  t100              route-month rows from T-100 Segment, all carriers
  ontime_monthly    per origin airport and month: flights, delays, cancellations, taxi-out
  catchment         population within CATCHMENT_MI of each airport, 2020 and latest year
  meta              data window and build facts, quoted by the agent as "data as of"
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "airports.duckdb"

CATCHMENT_MI = 60  # assumption: a typical drive-to-airport radius

ONTIME_COLS = ["Year", "Month", "Origin", "DepDel15", "TaxiOut", "Cancelled", "Diverted", "CancellationCode"]


def load_airports() -> pd.DataFrame:
    a = pd.read_csv(RAW / "ourairports" / "airports.csv", keep_default_na=False, na_values=[""])
    a = a[(a.iso_country.isin(["US", "PR", "VI", "GU", "AS", "MP"])) & a.iata_code.notna()]
    a = a.assign(
        iata=a.iata_code.str.upper(),
        icao=a.icao_code.fillna(a.gps_code),
        state=a.iso_region.str.split("-").str[-1],
    )
    # One row per IATA code: prefer scheduled-service, larger airports
    rank = {"large_airport": 0, "medium_airport": 1, "small_airport": 2}
    a = a.assign(_r=a.type.map(rank).fillna(3), _s=(a.scheduled_service != "yes").astype(int))
    a = a.sort_values(["iata", "_s", "_r"]).drop_duplicates("iata")
    return a[["iata", "icao", "ident", "name", "municipality", "state", "iso_country",
              "latitude_deg", "longitude_deg", "type", "scheduled_service"]].rename(
        columns={"latitude_deg": "lat", "longitude_deg": "lon", "ident": "ourairports_ident"})


def load_runways(airports: pd.DataFrame) -> pd.DataFrame:
    r = pd.read_csv(RAW / "ourairports" / "runways.csv", keep_default_na=False, na_values=[""])
    r = r[(r.closed == 0) & r.airport_ident.isin(airports.ourairports_ident)]
    # Skip helipads and water lanes; they add no airline capacity
    r = r[~r.le_ident.fillna("").str.startswith("H") & ~r.surface.fillna("").str.upper().str.contains("WATER")]
    g = r.groupby("airport_ident").agg(runways=("id", "count"), longest_runway_ft=("length_ft", "max")).reset_index()
    m = airports[["iata", "ourairports_ident"]].merge(g, left_on="ourairports_ident", right_on="airport_ident")
    return m[["iata", "runways", "longest_runway_ft"]]


def load_t100() -> pd.DataFrame:
    frames = []
    for z in sorted((RAW / "t100").glob("t100_segment_*.zip")):
        with zipfile.ZipFile(z) as zf:
            name = next(n for n in zf.namelist() if n.startswith("T_T100"))
            df = pd.read_csv(zf.open(name), dtype={"CLASS": "category", "CARRIER": "category"})
        frames.append(df)
        print(f"  {z.name}: {len(df):,} rows")
    t = pd.concat(frames, ignore_index=True)
    t.columns = [c.lower() for c in t.columns]
    return t


def load_ontime() -> pd.DataFrame:
    """Aggregate each month on read so 12 months of flights never sit in memory at once."""
    out = []
    files = sorted((RAW / "ontime").glob("ontime_*.zip"))
    if len(files) < 12:
        print(f"  WARNING: only {len(files)} of 12 on-time months present; congestion KPIs cover fewer months")
    for z in files:
        with zipfile.ZipFile(z) as zf:
            name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
            df = pd.read_csv(zf.open(name), usecols=ONTIME_COLS, low_memory=False)
        g = df.groupby(["Year", "Month", "Origin"]).agg(
            flights=("Origin", "size"),
            dep_del15=("DepDel15", "sum"),
            cancelled=("Cancelled", "sum"),
            cancelled_weather=("CancellationCode", lambda s: (s == "B").sum()),
            cancelled_nas=("CancellationCode", lambda s: (s == "C").sum()),
            diverted=("Diverted", "sum"),
            taxi_out_sum=("TaxiOut", "sum"),
            taxi_out_n=("TaxiOut", "count"),
        ).reset_index()
        out.append(g)
        print(f"  {z.name}: {len(df):,} flights")
    o = pd.concat(out, ignore_index=True)
    o.columns = ["year", "month", "iata", *o.columns[3:]]
    return o


def load_catchment(airports: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    popf = sorted((RAW / "census").glob("co-est*-alldata.csv"))[-1]
    pop = pd.read_csv(popf, encoding="latin-1", dtype={"STATE": str, "COUNTY": str})
    pop = pop[pop.SUMLEV == 50]
    latest = max(int(c[-4:]) for c in pop.columns if c.startswith("POPESTIMATE2"))
    pop = pop.assign(geoid=pop.STATE + pop.COUNTY)[["geoid", "POPESTIMATE2020", f"POPESTIMATE{latest}"]]
    with zipfile.ZipFile(RAW / "census" / "gaz_counties.zip") as zf:
        gaz = pd.read_csv(zf.open(zf.namelist()[0]), sep="|", dtype={"GEOID": str})
    gaz.columns = [c.strip() for c in gaz.columns]
    cty = gaz.merge(pop, left_on="GEOID", right_on="geoid")

    # Haversine distance from every airport to every county centroid (vectorised)
    R = 3958.8
    alat, alon = np.radians(airports.lat.to_numpy())[:, None], np.radians(airports.lon.to_numpy())[:, None]
    clat, clon = np.radians(cty.INTPTLAT.to_numpy())[None, :], np.radians(cty.INTPTLONG.to_numpy())[None, :]
    d = 2 * R * np.arcsin(np.sqrt(np.sin((clat - alat) / 2) ** 2 + np.cos(alat) * np.cos(clat) * np.sin((clon - alon) / 2) ** 2))
    near = d <= CATCHMENT_MI
    p0, p1 = cty.POPESTIMATE2020.to_numpy(), cty[f"POPESTIMATE{latest}"].to_numpy()
    c = pd.DataFrame({
        "iata": airports.iata.to_numpy(),
        "pop_2020": near @ p0,
        "pop_latest": near @ p1,
        "counties": near.sum(axis=1),
    })
    c["pop_latest_year"] = latest
    return c[c.counties > 0], latest


def main() -> int:
    print("Airports and runways (OurAirports)")
    airports = load_airports()

    print("T-100 Segment")
    t100 = load_t100()
    # Keep only airports that actually see T-100 traffic as origin or destination
    seen = set(t100.origin) | set(t100.dest)
    airports = airports[airports.iata.isin(seen)].reset_index(drop=True)
    runways = load_runways(airports)
    print(f"  {len(airports):,} airports with T-100 traffic, {len(runways):,} with runway data")

    print("On-time performance")
    ontime = load_ontime()

    print(f"Catchment population within {CATCHMENT_MI} mi")
    catchment, pop_year = load_catchment(airports)

    last = t100[["year", "month"]].drop_duplicates().sort_values(["year", "month"]).iloc[-1]
    meta = pd.DataFrame({
        "key": ["t100_latest", "ontime_first", "ontime_latest", "census_latest_year", "catchment_mi", "built"],
        "value": [
            f"{int(last.year)}-{int(last.month):02d}",
            f"{int(ontime.year.min())}-{int(ontime[ontime.year == ontime.year.min()].month.min()):02d}" if len(ontime) else "",
            f"{int(ontime.year.max())}-{int(ontime[ontime.year == ontime.year.max()].month.max()):02d}" if len(ontime) else "",
            str(pop_year), str(CATCHMENT_MI), pd.Timestamp.now().strftime("%Y-%m-%d"),
        ],
    })

    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    for name, df in {"airports": airports, "runways": runways, "t100": t100,
                     "ontime_monthly": ontime, "catchment": catchment, "meta": meta}.items():
        con.register("df", df)
        con.execute(f"create table {name} as select * from df")
        con.unregister("df")
        print(f"  table {name}: {len(df):,} rows")
    con.close()
    print(f"wrote {DB.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
