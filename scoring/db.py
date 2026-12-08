"""Shared access to data/airports.duckdb and the data window it covers."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "airports.duckdb"


def connect(path: Path | str = DB_PATH) -> duckdb.DuckDBPyConnection:
    if not Path(path).exists():
        raise FileNotFoundError(f"{path} not found. Run: uv run python -m etl.download && uv run python -m etl.build_db")
    return duckdb.connect(str(path), read_only=True)


@dataclass(frozen=True)
class Window:
    """Latest 12 months of T-100 and the same 12 months three years earlier."""
    start: int  # yyyymm, inclusive
    end: int
    base_start: int
    base_end: int
    label: str
    base_label: str


def _shift(ym: int, months: int) -> int:
    y, m = divmod(ym, 100)
    total = y * 12 + (m - 1) + months
    return (total // 12) * 100 + total % 12 + 1


def _label(a: int, b: int) -> str:
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return f"{names[a % 100 - 1]} {a // 100} – {names[b % 100 - 1]} {b // 100}"


def window_from_latest(latest: str) -> Window:
    """latest is 'YYYY-MM' (the last month of T-100 data)."""
    end = int(latest.replace("-", ""))
    start = _shift(end, -11)
    base_end, base_start = _shift(end, -36), _shift(start, -36)
    return Window(start, end, base_start, base_end, _label(start, end), _label(base_start, base_end))


def meta(con: duckdb.DuckDBPyConnection) -> dict[str, str]:
    return dict(con.execute("select key, value from meta").fetchall())


@lru_cache(maxsize=1)
def default_connection() -> duckdb.DuckDBPyConnection:
    return connect()
