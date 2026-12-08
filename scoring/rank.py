"""Investment Opportunity Score: weighted percentiles of five KPIs, minus feasibility penalties.

score = sum(weight_k * percentile_k) / sum(weight_k over KPIs with data) - penalty

Percentiles are taken within the airport's peer group (FAA hub size by default),
so a medium hub is compared with medium hubs, not with LAX.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from .kpis import compute_kpis

CONFIG_PATH = Path(__file__).resolve().parent.parent / "weights.yaml"

KPIS = ["demand_growth", "congestion", "capacity_utilization", "scale", "catchment_growth"]

# Raw columns behind each KPI. Congestion averages the percentiles of its parts.
KPI_COLUMNS = {
    "demand_growth": ["pax_cagr_3y"],
    "congestion": ["avg_taxi_out", "del15_rate", "cancel_rate", "ops_per_runway"],
    "capacity_utilization": ["load_factor"],
    "scale": ["log_pax"],
    "catchment_growth": ["catchment_growth"],
}


@dataclass
class Config:
    weights: dict[str, float]
    alternatives: dict[str, dict[str, float]] = field(default_factory=dict)
    peer_group: str = "hub"
    min_passengers: int = 10_000
    penalties: dict[str, dict] = field(default_factory=dict)


def load_config(path: Path | str = CONFIG_PATH) -> Config:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return Config(
        weights=raw["weights"],
        alternatives=raw.get("alternatives", {}),
        peer_group=raw.get("peer_group", "hub"),
        min_passengers=raw.get("min_passengers", 10_000),
        penalties=raw.get("feasibility_penalties", {}) or {},
    )


def validate_weights(weights: dict[str, float]) -> dict[str, float]:
    unknown = set(weights) - set(KPIS)
    if unknown:
        raise ValueError(f"unknown KPI(s) {sorted(unknown)}; valid: {KPIS}")
    w = {k: float(weights.get(k, 0)) for k in KPIS}
    if any(v < 0 for v in w.values()) or sum(w.values()) <= 0:
        raise ValueError("weights must be non-negative and not all zero")
    return w


# Compared against every airport, not just peers: a renovation's return grows with
# absolute traffic, so size must count across hub groups.
NATIONAL_COLUMNS = {"log_pax"}


def percentiles(df: pd.DataFrame, group: str | None) -> pd.DataFrame:
    """Percentile (0-100) of every KPI column, higher = stronger investment signal."""
    out = pd.DataFrame(index=df.index)
    cols = sorted({c for cs in KPI_COLUMNS.values() for c in cs})
    for c in cols:
        s = df[c]
        by_peer = group and c not in NATIONAL_COLUMNS
        ranked = s.groupby(df[group]).rank(pct=True) if by_peer else s.rank(pct=True)
        out[c] = ranked * 100
    for kpi, cs in KPI_COLUMNS.items():
        out[f"pct_{kpi}"] = out[cs].mean(axis=1, skipna=True)  # NaN only if every part is missing
    return out[[f"pct_{k}" for k in KPIS]]


def weighted_score(pct: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    """Weighted mean over the KPIs that have data, so a missing KPI is not counted as zero."""
    w = pd.Series(validate_weights(weights))
    vals = pct[[f"pct_{k}" for k in KPIS]].set_axis(KPIS, axis=1)
    have = vals.notna()
    num = (vals.fillna(0) * w).sum(axis=1)
    den = (have * w).sum(axis=1)
    return num / den.where(den > 0)


def confidence(row: pd.Series) -> str:
    missing = len(row["missing_kpis"])
    months = row.get("ontime_months")
    if missing == 0 and pd.notna(months) and months >= 10:
        return "high"
    if missing <= 1:
        return "medium"
    return "low"


def score_airports(con: duckdb.DuckDBPyConnection, config: Config | None = None,
                   weights: dict[str, float] | None = None, peer_group: str | None = None,
                   kpis: pd.DataFrame | None = None) -> pd.DataFrame:
    """Score every eligible US airport. Returns KPIs, percentiles, score, rank and confidence."""
    cfg = config or load_config()
    w = validate_weights(weights or cfg.weights)
    group = peer_group or cfg.peer_group
    df = kpis if kpis is not None else compute_kpis(con, cfg.min_passengers)
    attrs = dict(df.attrs)  # pandas drops attrs on join; restore at the end
    df = df.copy()

    pct = percentiles(df, "hub" if group == "hub" else None)
    df = df.join(pct)
    df["base_score"] = weighted_score(pct, w)
    df["penalty"] = df.iata.map(lambda c: cfg.penalties.get(c, {}).get("points", 0))
    df["penalty_reason"] = df.iata.map(lambda c: cfg.penalties.get(c, {}).get("reason"))
    df["score"] = (df.base_score - df.penalty).clip(0, 100).round(1)
    df["missing_kpis"] = [[k for k in KPIS if pd.isna(r[f"pct_{k}"])] for _, r in pct.iterrows()]
    df["confidence"] = df.apply(confidence, axis=1)

    for name, alt in cfg.alternatives.items():
        df[f"score_{name}"] = (weighted_score(pct, alt) - df.penalty).clip(0, 100).round(1)

    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df["rank_national"] = range(1, len(df) + 1)
    df.attrs.update(attrs, weights=w, peer_group=group)
    return df


def rank_subset(scored: pd.DataFrame, iatas: list[str], alternatives: list[str] | None = None) -> pd.DataFrame:
    """Rank a chosen set of airports, with their rank under each alternative weighting."""
    sub = scored[scored.iata.isin([c.upper() for c in iatas])].copy()
    sub = sub.sort_values("score", ascending=False).reset_index(drop=True)
    sub["rank"] = range(1, len(sub) + 1)
    alts = alternatives if alternatives is not None else [c[6:] for c in scored.columns if c.startswith("score_")]
    for a in alts:
        sub[f"rank_{a}"] = sub[f"score_{a}"].rank(ascending=False, method="min").astype(int)
    return sub


def sensitivity_note(sub: pd.DataFrame, top_n: int = 3) -> str | None:
    """Plain-language warning if the top of the ranking changes under alternative weights."""
    alt_cols = [c for c in sub.columns if c.startswith("rank_") and c != "rank_national"]
    if not alt_cols or len(sub) < 2:
        return None
    n = min(top_n, len(sub))
    base_top = set(sub.nsmallest(n, "rank").iata)
    changed = [c[5:] for c in alt_cols if set(sub.nsmallest(n, c).iata) != base_top]
    if not changed:
        return f"The top {n} is the same under every alternative weighting (robust)."
    return f"The top {n} changes under the {', '.join(changed)} weighting(s): the ranking is weight-sensitive."
