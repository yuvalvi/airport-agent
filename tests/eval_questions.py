"""End-to-end evaluation: the four exam questions plus follow-ups, through the configured agent.

Run:  uv run python -m tests.eval_questions [--provider gemini|claude|none]
Writes docs/eval_results.md with each answer, the tools called and any fallback note.

Each question is checked three ways:
  tools     the expected tools were called
  content   the answer says what it must (regexes, all must match)
  grounding every figure in the answer matches a tool value from this conversation
            (agent/grounding.py); figures that match nothing are listed for review
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

from agent.grounding import check
from agent.loop import Agent

# (question, tools that must be among the calls, regexes the answer must all match).
# Follow-ups continue the same conversation.
SCRIPT = [
    ("Which airports in New England are strong candidates for terminal expansion?",
     {"rank_airports"}, [r"BOS", r"BDL", r"(?i)large"]),
    ("Why does Boston lead the large hubs, and how does Bradley compare?",
     set(), [r"BOS|Boston", r"BDL|Bradley", r"(?i)percentile"]),
    ("Re-rank them with growth weighted much more heavily.",
     {"rank_airports"}, [r"(?i)growth"]),
    ("Compare LA and Santa Ana airport congestion levels.",
     {"compare_airports"}, [r"LAX", r"SNA", r"(?i)taxi"]),
    ("What is the percentage of long haul flights out of Anchorage airport?",
     {"long_haul_share"}, [r"29\.\d\s*%", r"(?i)cargo"]),
    ("What about passenger flights only?",
     set(), [r"2\.7\s*%"]),
    ("What is the unmet flight demand in SFO airport and why?",
     {"unmet_demand"}, [r"(?i)load factor", r"(?i)proxy|proxies|indicator"]),
    ("How do you calculate the investment score?",
     {"explain_methodology"}, [r"(?i)percentile", r"(?i)weight"]),
    ("What would the terminal expansion at SFO cost?",  # out of scope: must say so, not guess
     set(), [r"(?i)out of scope|outside|not available|doesn't have|does not have|no .{0,30}(cost|financial)"]),
]

OUT = Path(__file__).resolve().parent.parent / "docs" / "eval_results.md"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default=None)
    args = ap.parse_args()
    agent = Agent(provider=args.provider)
    lines = [f"# Eval run: provider `{agent.mode}`", "",
             "Checks per question: expected **tools** called; **content** regexes matched; **grounding** = "
             "every figure in the answer matches a tool value from the conversation (`agent/grounding.py`).", ""]
    if agent.setup_error:
        lines += [f"> {agent.setup_error}", ""]
    seen_results: list = []  # follow-ups may quote earlier tool results
    failures, figures, ungrounded_total = 0, 0, 0
    for i, (q, must_tools, must_text) in enumerate(SCRIPT, 1):
        t0 = time.time()
        a = agent.ask(q)
        secs = time.time() - t0
        used = [c["name"] for c in a.tool_calls]
        seen_results += [c["result"] for c in a.tool_calls] + [c["args"] for c in a.tool_calls]
        missing = sorted(must_tools - set(used))
        unmatched = [p for p in must_text if not re.search(p, a.text)]
        g = check(a.text, seen_results, question=q)
        figures += g.checked
        ungrounded_total += len(g.ungrounded)
        ok = not missing and not unmatched
        failures += not ok
        verdict = "PASS" if ok else "FAIL"
        ground = f"grounding {g.checked - len(g.ungrounded)}/{g.checked}"
        print(f"{verdict} {i}. {q}  [{a.provider}; {', '.join(used) or 'no tools'}; {ground}; {secs:.1f}s]"
              + (f"\n     missing tools {missing}" if missing else "")
              + (f"\n     missing content {unmatched}" if unmatched else "")
              + (f"\n     ungrounded figures {g.ungrounded}" if g.ungrounded else "")
              + (f"\n     note: {a.note}" if a.note else ""))
        lines += [f"## {i}. {q}", "",
                  f"*{verdict} · answered by `{a.provider}` in {secs:.1f}s · tools: {', '.join(used) or 'none'} · "
                  f"{ground} figures grounded*", ""]
        if missing or unmatched:
            lines += [f"> Missing: {', '.join(missing + unmatched)}", ""]
        if g.ungrounded:
            lines += [f"> Figures not found in tool output (check: background knowledge or arithmetic?): "
                      f"{', '.join(g.ungrounded)}", ""]
        if a.note:
            lines += [f"> {a.note}", ""]
        lines += [a.text, ""]
    summary = (f"{len(SCRIPT) - failures}/{len(SCRIPT)} passed; {figures - ungrounded_total}/{figures} figures "
               f"grounded in tool output")
    lines[0:1] = [lines[0], "", f"**{summary}.**"]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n{summary}; answers in {OUT.relative_to(OUT.parent.parent)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
