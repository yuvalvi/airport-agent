# Where and how AI is used

Part of the [design document](../DESIGN.md). Code: `agent/` (loop, tools, prompts, grounding).

## Division of work

The rule: **code computes, the LLM reads and explains.**

| Task | Done by |
|---|---|
| Every number: KPIs, percentiles, scores, ranks, shares | Deterministic code (`scoring/`, `agent/tools.py`) |
| Understanding the question, resolving names ("LA" → LAX, "New England" → six states) | LLM (with `find_airports` as a lookup tool) |
| Choosing which tools to call and with what arguments, including custom weights for follow-ups | LLM |
| Explaining results, structuring the answer, stating assumptions | LLM, constrained by the system prompt |
| Background context ("why" questions) | LLM general knowledge, explicitly labeled as background |
| Voice transcription | Gemini |

The model is Gemini (free tier). The tool schemas are provider-neutral, so swapping in another model is one small class. With no key, the chat explains how to add a key instead of answering.

## Guardrails

- The system prompt forbids stating any number not returned by a tool, and tells the model to present rankings per hub tier and never compare scores across tiers. For a choice across tiers it calls `shortlist_across_tiers`, which uses absolute measures instead.
- The eval enforces the tier rule: any sentence comparing the scores of airports in different tiers fails the question.
- Every tool result carries `source`, `as_of` and `caveats`, so the model always has the provenance it must quote.
- The UI's evidence panel shows the raw tool calls behind each answer, so an analyst can check the numbers against the model's prose.

## Grounding check

`agent/grounding.py` enforces the prompt rule in code. Every figure in an LLM answer (82%, 21.0M, 16.1 min, 89th percentile) must round to a value that some tool returned in the conversation. Unmatched figures go back to the model once to correct; anything still unmatched is flagged under the answer.

It earned its place on the first run: Gemini stated LAX's taxi-out as 21.9 min when the tool returned 18.2.

The committed Gemini eval (`tests/eval_questions.py`, results in [eval_results.md](eval_results.md)) passes 11/11 questions with 231 of 232 figures grounded (the one flagged figure is a penalty written as "-10" where the tool says 10 points; it is shown to the user as unverified), no score comparisons across tiers, and every cross-tier answer naming the tool's pick.

**Limits:** it checks numbers, not claims made in words, and a figure that happens to equal some unrelated tool value would pass.
