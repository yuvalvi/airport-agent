"""The grounding check catches figures that no tool returned (no database needed)."""

from agent.grounding import check, tool_values

RESULT = {"data": [{"iata": "BOS", "pax_12m": 20984982.0, "load_factor": 0.8123, "avg_taxi_out": 21.64,
                    "pax_cagr_3y": 0.0251, "scale_percentile_vs_peers": 96.2, "new_service": False}],
          "caveats": ["Long-haul defined as a flight segment of 3000+ miles."]}


def test_formatted_tool_values_are_grounded():
    text = ("BOS handled 21.0M passengers (20,984,982), growing 2.5% a year, with a load factor of 81% "
            "and 21.6 min average taxi-out; scale is at the 96th percentile. Long-haul means 3,000+ miles.")
    g = check(text, [RESULT])
    assert g.ok, g.ungrounded
    assert g.checked >= 6


def test_invented_figures_are_flagged():
    g = check("BOS will need about 4.2M more seats and 35% more gates by 2030.", [RESULT])
    assert g.ungrounded == ["4.2M", "35%"]  # 2030 is a year, skipped


def test_small_percentages_and_decimals_are_checked():
    g = check("Growth is 2.5% a year, or 9.9 percent; taxi-out rose 1.5 min.", [RESULT])
    assert g.checked == 3 and g.ungrounded == ["9.9 percent", "1.5"]


def test_plain_numbers_do_not_match_shares_times_100():
    # load_factor 0.8123 grounds "81%" but must not ground a bare "81.2 min"
    assert check("Taxi-out is 81.2 min.", [RESULT]).ungrounded == ["81.2"]


def test_small_counts_and_question_numbers_are_skipped():
    g = check("The top 3 airports over 3 years; you asked about 2,500 miles.", [RESULT],
              question="What changes at 2,500 miles?")
    assert g.checked == 0


def test_period_labels_are_not_millions():
    assert check("| Airport | 12M Passengers |", [RESULT]).checked == 0


def test_agent_repairs_ungrounded_figures_once():
    from agent.loop import Agent, Answer

    class Fake:
        name = "fake"

        def __init__(self):
            self.prompts = []

        def ask(self, q, progress=None):
            self.prompts.append(q)
            if len(self.prompts) == 1:
                return Answer("LAX taxi-out is 21.9 min.", [{"name": "t", "args": {}, "result": {"taxi": 18.19}}], "fake")
            return Answer("LAX taxi-out is 18.2 min.", [], "fake")

    agent = Agent()
    agent.llm = Fake()
    a = agent.ask("Compare LAX taxi-out")
    assert a.text == "LAX taxi-out is 18.2 min."
    assert "21.9" in agent.llm.prompts[1] and "Corrected 1" in a.note


def test_tool_values_ignore_booleans_and_read_numbers_in_text():
    vals = tool_values([RESULT])
    assert 3000.0 in vals and 0.0 not in vals
