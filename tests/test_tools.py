"""Integration tests for agent tools against the real database (skipped if not built)."""

import json

import pytest

from scoring.db import DB_PATH

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="run etl.download and etl.build_db first")


@pytest.fixture(scope="module")
def tools():
    from agent import tools
    return tools


def test_every_tool_returns_json_with_provenance(tools):
    calls = {
        "find_airports": {"query": "New England"},
        "get_airport_profile": {"iata": "SFO"},
        "rank_airports": {"region": "New England", "top_n": 3},
        "shortlist_across_tiers": {"region": "New England"},
        "compare_airports": {"airports": ["LAX", "SNA"]},
        "long_haul_share": {"iata": "ANC"},
        "unmet_demand": {"iata": "SFO"},
        "explain_methodology": {},
    }
    for name, args in calls.items():
        out = tools.call_tool(name, args)
        json.dumps(out)  # must serialise
        assert "error" not in out, (name, out)
        assert out["data"], name
        assert out["source"] and out["as_of"], name


def test_la_alias_is_los_angeles_not_louisiana(tools):
    out = tools.find_airports("LA")
    assert [a["iata"] for a in out["data"]] == ["LAX"]


def test_region_ranking_is_new_england_only(tools):
    out = tools.rank_airports(region="New England", top_n=50)
    assert {a["state"] for a in out["data"]} <= {"ME", "NH", "VT", "MA", "RI", "CT"}
    assert [a["iata"] for a in out["data"]][:1] and out["total_ranked"] >= 5


def test_custom_weights_change_ranking(tools):
    base = [a["iata"] for a in tools.rank_airports(region="New England")["data"]]
    size = [a["iata"] for a in tools.rank_airports(region="New England", weights={"scale": 1})["data"]]
    assert size[0] == "BOS" and base != size


def test_anchorage_long_haul_is_mostly_cargo(tools):
    d = tools.long_haul_share("ANC")["data"]
    assert d["long_haul_share_all_flights"] > 3 * d["long_haul_share_passenger_flights"]


def test_every_busy_t100_origin_joins_an_airport():
    """A code change (PBI -> DJT) once dropped a 4M-passenger airport silently. Nothing busy may go unmatched."""
    from scoring.db import default_connection
    from scoring.kpis import unmatched_origins
    missing = unmatched_origins(default_connection())
    assert missing.empty, f"add to CODE_ALIASES: {missing.to_dict('records')}"


def test_renamed_airport_keeps_its_full_history(tools):
    out = tools.get_airport_profile("PBI")  # old code still works
    p = out["data"]
    assert p["iata"] == "DJT" and p["pax_12m"] > 3_000_000 and not p["new_service"]
    assert any("PBI is now coded DJT" in c for c in out["caveats"])
    assert tools.long_haul_share("PBI")["data"]["departures_all"] > 10_000


def test_unknown_inputs_return_errors_not_exceptions(tools):
    assert tools.get_airport_profile("ZZZ")["data"] is None
    assert "error" in tools.call_tool("nope", {})
    assert "error" in tools.call_tool("get_airport_profile", {"bogus": 1})
    assert tools.rank_airports(region="Atlantis")["data"] is None


def test_routes_into_a_renamed_airport_are_not_split(tools):
    from scoring.db import default_connection
    from scoring.kpis import full_routes
    dests = full_routes(default_connection(), "EWR", limit=500).dest.tolist()
    assert "PBI" not in dests


def test_tier_rank_is_text_with_tier_size(tools):
    r = tools.get_airport_profile("BOS")["data"]
    assert r["us_rank_in_tier"].endswith("US large hubs") and " of " in r["us_rank_in_tier"]


def test_shortlist_has_no_scores_and_covers_nonhub_only_regions(tools):
    d = tools.shortlist_across_tiers(region="New England")["data"]
    assert all("score" not in r for r in d["candidates"])
    assert tools.shortlist_across_tiers(region="Delaware")["data"]["pick"] == "ILG"
