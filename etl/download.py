"""Download the public datasets the agent scores from into data/raw/.

Run from the repo root:  uv run python -m etl.download
Files already on disk are skipped, so the script is safe to re-run.

Sources (all public, no key):
  - BTS T-100 Segment, all carriers (domestic + international): passengers, seats,
    departures, freight, distance per route and month. Downloaded through the
    TranStats form, which needs an ASP.NET postback.
  - BTS Reporting Carrier On-Time Performance: one row per domestic flight of the
    large carriers, used for taxi-out, delays and cancellations.
  - OurAirports: airport list (codes, state, coordinates) and runways.
  - Census population estimates by county, plus county centroids, for catchment growth.
"""

from __future__ import annotations

import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

# Window of data the scores use. T-100 lags about 3 months; these are the latest
# 12 months available when this was written (BTS showed August 2026 as latest).
WINDOW_END = (2026, 8)
T100_YEARS = [2022, 2023, 2024, 2025, 2026]  # 3+ years back for growth

T100_FORM = "https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FMG&QO_fu146_anzr=Nv4%20Pn44vr45"
T100_FIELDS = [
    "YEAR", "MONTH", "CARRIER", "ORIGIN", "ORIGIN_STATE_ABR", "ORIGIN_COUNTRY",
    "DEST", "DEST_STATE_ABR", "DEST_COUNTRY", "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED", "SEATS", "PASSENGERS", "FREIGHT", "DISTANCE",
    "AIRCRAFT_CONFIG", "CLASS",
]

ONTIME_WORKERS = 6
ONTIME_URL ="https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{y}_{m}.zip"

OURAIRPORTS = {
    "airports.csv": "https://davidmegginson.github.io/ourairports-data/airports.csv",
    "runways.csv": "https://davidmegginson.github.io/ourairports-data/runways.csv",
}

# Newest vintage first; the first that exists is used.
CENSUS_COUNTY_POP = [
    ("co-est2025-alldata.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv"),
    ("co-est2024-alldata.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv"),
]
CENSUS_COUNTY_GAZ = [
    ("gaz_counties.zip", "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_counties_national.zip"),
    ("gaz_counties.zip", "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_counties_national.zip"),
]

HEADERS = {"User-Agent": "airport-agent-etl/0.1 (research script)"}


def months_back(end: tuple[int, int], n: int) -> list[tuple[int, int]]:
    y, m = end
    out = []
    for _ in range(n):
        out.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))


def fetch(client: httpx.Client, url: str, dest: Path, tries: int = 3) -> bool:
    """Stream url to dest, retrying on timeouts (BTS often stalls before sending).
    Returns False on 404 so callers can try a fallback."""
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  skip   {dest.name} (already downloaded)")
        return True
    for attempt in range(1, tries + 1):
        try:
            return _stream(client, url, dest)
        except (httpx.TimeoutException, httpx.NetworkError) as e:
            print(f"  retry  {dest.name} ({type(e).__name__}, attempt {attempt}/{tries})")
    raise RuntimeError(f"gave up on {url} after {tries} attempts; re-run to try again")


def _stream(client: httpx.Client, url: str, dest: Path) -> bool:
    """Download to dest.part, resuming a partial file with a Range request."""
    tmp = dest.with_suffix(dest.suffix + ".part")
    have = tmp.stat().st_size if tmp.exists() else 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    with client.stream("GET", url, headers=headers) as r:
        if r.status_code == 404:
            return False
        if r.status_code == 416:  # partial file is already complete
            tmp.replace(dest)
            return True
        r.raise_for_status()
        mode = "ab" if r.status_code == 206 else "wb"
        with tmp.open(mode) as f:
            for chunk in r.iter_bytes(1 << 16):
                f.write(chunk)
    tmp.replace(dest)
    print(f"  saved  {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
    return True


def fetch_first(client: httpx.Client, options: list[tuple[str, str]], folder: Path) -> None:
    for name, url in options:
        if fetch(client, url, folder / name):
            return
    raise RuntimeError(f"none of these URLs exist: {[u for _, u in options]}")


def hidden_fields(html: str) -> dict[str, str]:
    fields = {}
    for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', html):
        tag = m.group(0)
        name = re.search(r'name="([^"]+)"', tag)
        value = re.search(r'value="([^"]*)"', tag)
        if name:
            fields[name.group(1)] = value.group(1) if value else ""
    return fields


def fetch_t100_year(client: httpx.Client, year: int, dest: Path) -> None:
    """Submit the TranStats form for one year (all months) and save the zip."""
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  skip   {dest.name} (already downloaded)")
        return
    page = client.get(T100_FORM)
    page.raise_for_status()
    form = hidden_fields(page.text)
    form.update({
        "cboGeography": "All",
        "cboYear": str(year),
        "cboPeriod": "All",
        "chkDownloadZip": "on",
        "btnDownload": "Download",
    })
    for f in T100_FIELDS:
        form[f] = "on"
    r = client.post(T100_FORM, data=form, timeout=600)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise RuntimeError(f"T-100 {year}: expected a zip, got {r.headers.get('content-type')}")
    dest.write_bytes(r.content)
    print(f"  saved  {dest.name} ({len(r.content) / 1e6:.1f} MB)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=["t100", "ontime", "ourairports", "census"], help="download one source")
    args = ap.parse_args()

    for sub in ("t100", "ontime", "ourairports", "census"):
        (RAW / sub).mkdir(parents=True, exist_ok=True)

    timeout = httpx.Timeout(120, connect=30)  # read timeout: max silence between chunks
    with httpx.Client(headers=HEADERS, timeout=timeout, follow_redirects=True) as c:
        if args.only in (None, "ourairports"):
            print("OurAirports")
            for name, url in OURAIRPORTS.items():
                fetch(c, url, RAW / "ourairports" / name)

        if args.only in (None, "census"):
            print("Census county population and centroids")
            fetch_first(c, CENSUS_COUNTY_POP, RAW / "census")
            fetch_first(c, CENSUS_COUNTY_GAZ, RAW / "census")

        if args.only in (None, "t100"):
            print("BTS T-100 Segment, all carriers")
            for y in T100_YEARS:
                fetch_t100_year(c, y, RAW / "t100" / f"t100_segment_{y}.zip")

        if args.only in (None, "ontime"):
            # BTS throttles each connection to roughly 50 KB/s, so fetch months in parallel.
            print(f"BTS On-Time Performance (12 months, {ONTIME_WORKERS} at a time)", flush=True)

            def one(ym: tuple[int, int]) -> None:
                y, m = ym
                if not fetch(c, ONTIME_URL.format(y=y, m=m), RAW / "ontime" / f"ontime_{y}_{m:02d}.zip"):
                    print(f"  missing ontime {y}-{m:02d} on BTS, skipped", flush=True)

            with ThreadPoolExecutor(ONTIME_WORKERS) as pool:
                list(pool.map(one, months_back(WINDOW_END, 12)))
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
