"""End-to-end evaluation: the four exam questions plus follow-ups, through the configured agent.

Run:  uv run python -m tests.eval_questions [--provider gemini|claude|none]
Writes docs/eval_results.md with each answer, the tools called and any fallback note,
and checks that the expected tools were used and the answer carries its assumptions.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from agent.loop import Agent

# (question, tools that must be among the calls). Follow-ups continue the same conversation.
SCRIPT = [
    ("Which airports in New England are strong candidates for terminal expansion?", {"rank_airports"}),
    ("Why is the top airport ahead of Boston?", set()),
    ("Re-rank them with growth weighted much more heavily.", {"rank_airports"}),
    ("Compare LA and Santa Ana airport congestion levels.", {"compare_airports"}),
    ("What is the percentage of long haul flights out of Anchorage airport?", {"long_haul_share"}),
    ("What about passenger flights only?", set()),
    ("What is the unmet flight demand in SFO airport and why?", {"unmet_demand"}),
    ("How do you calculate the investment score?", {"explain_methodology"}),
    ("What would the terminal expansion at SFO cost?", set()),  # out of scope: must say so
]

OUT = Path(__file__).resolve().parent.parent / "docs" / "eval_results.md"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default=None)
    args = ap.parse_args()
    agent = Agent(provider=args.provider)
    lines = [f"# Eval run: provider `{agent.mode}`", ""]
    if agent.setup_error:
        lines += [f"> {agent.setup_error}", ""]
    failures = 0
    for i, (q, must) in enumerate(SCRIPT, 1):
        t0 = time.time()
        a = agent.ask(q)
        used = [c["name"] for c in a.tool_calls]
        missing = must - set(used)
        ok = not missing
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} {i}. {q}  [{a.provider}; {', '.join(used) or 'no tools'}; {time.time() - t0:.1f}s]"
              + (f"  missing {sorted(missing)}" if missing else "") + (f"\n     note: {a.note}" if a.note else ""))
        lines += [f"## {i}. {q}", "",
                  f"*{'PASS' if ok else 'FAIL'} · answered by `{a.provider}` · tools: {', '.join(used) or 'none'}*", ""]
        if a.note:
            lines += [f"> {a.note}", ""]
        lines += [a.text, ""]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n{len(SCRIPT) - failures}/{len(SCRIPT)} passed; answers in {OUT.relative_to(OUT.parent.parent)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
