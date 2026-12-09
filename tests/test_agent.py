"""The agent loop without a real model: setup errors and failed calls are explained, never crash."""

from agent.loop import Agent, Answer


def test_missing_key_explains_how_to_fix_it(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    agent = Agent(provider="gemini")
    assert agent.mode == "unavailable" and "GEMINI_API_KEY" in agent.setup_error
    a = agent.ask("Compare BOS and PVD")
    assert "GEMINI_API_KEY" in a.text and not a.tool_calls


def test_unknown_provider_is_reported():
    agent = Agent(provider="none")
    assert agent.mode == "unavailable" and "gemini or claude" in agent.setup_error


def test_failed_model_call_is_reported_not_raised():
    class Down:
        name = "fake"

        def ask(self, q, progress=None):
            raise TimeoutError("quota exhausted")

    agent = Agent(provider="gemini")
    agent.llm = Down()
    a = agent.ask("Rank New England")
    assert "unavailable right now" in a.text and "quota exhausted" in a.text


def test_follow_up_sees_the_earlier_tool_results():
    """Follow-ups are grounded against every tool result so far, not just this turn's."""
    class Fake:
        name = "fake"
        turns = 0

        def ask(self, q, progress=None):
            Fake.turns += 1
            if Fake.turns == 1:
                return Answer("LAX handles 37.5M passengers.", [{"name": "t", "args": {}, "result": {"pax": 37.5e6}}])
            return Answer("As before, LAX has 37.5M passengers.", [])

    agent = Agent(provider="gemini")
    agent.llm = Fake()
    agent.ask("Tell me about LAX")
    a = agent.ask("And with more weight on growth?")
    assert a.note is None  # 37.5M is grounded by the first turn's tool result
