"""The no-key keyword mode must answer the four exam questions and simple follow-ups."""

import pytest

from scoring.db import DB_PATH

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="database not built")

EXAM = [
    ("Which airports in New England are strong candidates for terminal expansion?", ["rank_airports"]),
    ("Compare LA and Santa Ana airport congestion levels.", ["compare_airports"]),
    ("What is the percentage of long haul flights out of Anchorage airport?", ["long_haul_share"]),
    ("What is the unmet flight demand in SFO airport and why?", ["unmet_demand", "live_status"]),
]


@pytest.fixture()
def agent():
    from agent.loop import Agent
    return Agent(provider="none")


@pytest.mark.parametrize("question,expected_tools", EXAM)
def test_exam_questions_route_to_the_right_tools(agent, question, expected_tools):
    a = agent.ask(question)
    assert a.provider == "none"
    assert [c["name"] for c in a.tool_calls] == expected_tools
    assert "Assumptions and limits" in a.text


def test_compare_resolves_la_and_santa_ana(agent):
    a = agent.ask("Compare LA and Santa Ana airport congestion levels.")
    assert a.tool_calls[0]["args"]["airports"] == ["LAX", "SNA"]


def test_choice_across_tiers_uses_the_shortlist(agent):
    a = agent.ask("Should we put the money into BOS or BDL?")
    assert [c["name"] for c in a.tool_calls] == ["shortlist_across_tiers"]
    assert a.tool_calls[0]["result"]["data"]["pick"] == "BOS"
    a = agent.ask("If we can fund only one airport renovation in New England, which should it be?")
    assert a.tool_calls[0]["name"] == "shortlist_across_tiers" and "Pick:" in a.text


def test_follow_up_reuses_context(agent):
    agent.ask("What is the unmet flight demand in SFO airport and why?")
    a = agent.ask("and what is its long haul share?")
    assert a.tool_calls[0]["name"] == "long_haul_share"
    assert a.tool_calls[0]["args"]["iata"] == "SFO"


def test_missing_key_falls_back_without_crashing(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from agent.loop import Agent
    a = Agent(provider="gemini")
    assert a.mode == "none" and "GEMINI_API_KEY" in (a.setup_error or "")
    assert a.ask("Compare BOS and PVD").tool_calls


def test_same_tier_choice_uses_the_ranking(agent):
    a = agent.ask("Should we put the money into BOS or JFK?")
    assert [c["name"] for c in a.tool_calls] == ["rank_airports"]
    assert "BOS and JFK" in a.text
