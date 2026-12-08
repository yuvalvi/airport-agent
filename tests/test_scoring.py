"""Unit tests for the deterministic scoring logic (no database needed)."""

import numpy as np
import pandas as pd
import pytest

from scoring.db import window_from_latest
from scoring.kpis import hub_size
from scoring.rank import (
    KPIS, Config, percentiles, rank_subset, score_airports, sensitivity_note,
    validate_weights, weighted_score,
)

EQUAL = {k: 20 for k in KPIS}


def kpi_frame():
    """Three medium hubs and one large hub with hand-picked KPI values."""
    return pd.DataFrame({
        "iata": ["AAA", "BBB", "CCC", "LRG"],
        "hub": ["medium", "medium", "medium", "large"],
        "pax_cagr_3y": [0.10, 0.05, 0.00, 0.02],
        "added_pax_3y": [1.5e6, 0.7e6, 0.0, 2.3e6],
        "avg_taxi_out": [20.0, 15.0, 10.0, 25.0],
        "del15_rate": [0.25, 0.20, 0.15, 0.30],
        "cancel_nas_rate": [0.03, 0.02, 0.01, 0.04],
        "ops_per_runway": [60000, 40000, 20000, 100000],
        "load_factor": [0.90, 0.85, 0.80, 0.84],
        "log_pax": np.log10([6e6, 5e6, 4e6, 40e6]),
        "catchment_growth": [0.05, 0.03, 0.01, 0.00],
        "ontime_months": [12, 12, 12, 12],
    })


def test_window_spans_12_months_and_3_years_back():
    w = window_from_latest("2026-08")
    assert (w.start, w.end) == (202509, 202608)
    assert (w.base_start, w.base_end) == (202209, 202308)
    w = window_from_latest("2026-01")
    assert (w.start, w.end, w.base_start) == (202502, 202601, 202202)


@pytest.mark.parametrize("share,expected", [(0.02, "large"), (0.01, "large"), (0.005, "medium"),
                                            (0.001, "small"), (0.0001, "nonhub")])
def test_hub_size_uses_faa_thresholds(share, expected):
    assert hub_size(share) == expected


def test_validate_weights_rejects_unknown_and_negative():
    with pytest.raises(ValueError):
        validate_weights({"vibes": 10})
    with pytest.raises(ValueError):
        validate_weights({"scale": -1})
    assert validate_weights({"scale": 1})["congestion"] == 0


def test_percentiles_are_within_peer_group_except_scale():
    pct = percentiles(kpi_frame(), "hub")
    # Alone in its group, the large hub is at the 100th percentile of everything peer-based...
    assert pct.loc[3, "pct_demand_growth"] == 100
    # ...but scale is national, so it is still the biggest of all four.
    assert pct.loc[3, "pct_scale"] == 100
    assert pct.loc[0, "pct_scale"] == 75  # AAA: 3rd of 4 nationally
    # Among medium hubs, AAA leads every peer signal...
    assert pct.loc[0, ["pct_congestion", "pct_capacity_utilization"]].eq(100).all()
    # ...but demand growth mixes its peer growth rate (100) with passengers added nationally (3rd of 4: 75)
    assert pct.loc[0, "pct_demand_growth"] == pytest.approx(87.5)


def test_weighted_score_ignores_missing_kpis_instead_of_zeroing_them():
    pct = pd.DataFrame({f"pct_{k}": [80.0] for k in KPIS})
    pct.loc[0, "pct_catchment_growth"] = np.nan
    assert weighted_score(pct, EQUAL).iloc[0] == pytest.approx(80.0)


def test_weights_change_the_order():
    df = kpi_frame()
    pct = percentiles(df, None)
    growth = weighted_score(pct, {"demand_growth": 1})
    size = weighted_score(pct, {"scale": 1})
    assert df.iata[growth.idxmax()] == "AAA"
    assert df.iata[size.idxmax()] == "LRG"


def test_penalty_lowers_score_and_reason_is_kept():
    cfg = Config(weights=EQUAL, peer_group="hub",
                 penalties={"AAA": {"points": 30, "reason": "curfew"}})
    s = score_airports(None, config=cfg, kpis=kpi_frame()).set_index("iata")
    no_pen = score_airports(None, config=Config(weights=EQUAL), kpis=kpi_frame()).set_index("iata")
    assert s.loc["AAA", "score"] == pytest.approx(no_pen.loc["AAA", "score"] - 30)
    assert s.loc["AAA", "penalty_reason"] == "curfew"


def test_confidence_drops_when_data_is_missing():
    df = kpi_frame()
    df.loc[1, ["avg_taxi_out", "del15_rate", "cancel_nas_rate", "ops_per_runway"]] = np.nan
    df.loc[1, "catchment_growth"] = np.nan
    df.loc[2, "ontime_months"] = 3
    s = score_airports(None, config=Config(weights=EQUAL), kpis=df).set_index("iata")
    assert s.loc["AAA", "confidence"] == "high"
    assert s.loc["BBB", "confidence"] == "low"
    assert s.loc["BBB", "missing_kpis"] == ["congestion", "catchment_growth"]
    assert s.loc["CCC", "confidence"] == "medium"


def test_rank_subset_and_sensitivity_note():
    # National peer group: otherwise LRG, alone among large hubs, tops every weighting.
    cfg = Config(weights=EQUAL, peer_group="national",
                 alternatives={"size_only": {"scale": 1}, "growth_only": {"demand_growth": 1}})
    s = score_airports(None, config=cfg, kpis=kpi_frame())
    sub = rank_subset(s, ["aaa", "bbb", "lrg"])
    assert list(sub["rank"]) == [1, 2, 3]
    assert sub.iata.iloc[0] == "AAA"
    assert sub.set_index("iata").loc["LRG", "rank_size_only"] == 1
    note = sensitivity_note(sub, top_n=1)
    assert "size_only" in note and "weight-sensitive" in note


def test_hub_peer_group_ranks_within_tiers_large_first():
    # A small airport's peer-relative score must never be ranked above a large hub's.
    s = score_airports(None, config=Config(weights=EQUAL, peer_group="hub"), kpis=kpi_frame())
    assert s.iata.iloc[0] == "LRG" and s.tier_rank.iloc[0] == 1
    assert list(s[s.hub == "medium"].tier_rank) == [1, 2, 3]
    sub = rank_subset(s, ["aaa", "ccc", "lrg"])
    assert list(sub.iata) == ["LRG", "AAA", "CCC"]
    assert list(sub["rank"]) == [1, 1, 2]
