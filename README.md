# Airport Investment Intelligence Agent

A chat agent that helps analysts find US airports where a renovation adding flight and passenger capacity is most likely to pay off. Public BTS and FAA data feed a deterministic scoring engine; the language model only chooses which tool to call and explains the numbers those tools return.

Work in progress. The build plan is in [docs/brief.html](docs/brief.html).

## Run it

Requires [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 for you).

```powershell
uv sync
Copy-Item .env.example .env
```

Then choose the chat model in `.env`:

| `LLM_PROVIDER` | Cost | What you need |
|---|---|---|
| `gemini` (default) | Free tier | A free key from [Google AI Studio](https://aistudio.google.com/apikey) in `GEMINI_API_KEY` |
| `claude` | Paid | `ANTHROPIC_API_KEY`, and `uv sync --extra claude` |
| `none` | Free | Nothing. Questions are routed to the scoring tools by keywords; answers are less conversational but every number is the same. |

No keys are stored in this repository. All data sources (BTS, FAA, OurAirports, Census, OpenSky) work without a key.
