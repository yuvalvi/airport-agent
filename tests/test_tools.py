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


def test_unknown_inputs_return_errors_not_exceptions(tools):
    assert tools.get_airport_profile("ZZZ")["data"] is None
    assert "error" in tools.call_tool("nope", {})
    assert "error" in tools.call_tool("get_airport_profile", {"bogus": 1})
    assert tools.rank_airports(region="Atlantis")["data"] is None
