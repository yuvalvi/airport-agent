# Airport Investment Intelligence Agent

A chat agent that helps analysts find US airports where a renovation adding flight and passenger capacity is most likely to pay off. Public BTS, OurAirports and Census data feed a **deterministic scoring engine**; the language model only chooses which tool to call and explains the numbers those tools return. Every answer states its data period, assumptions and confidence.

It answers questions such as:

- Which airports in New England are strong candidates for terminal expansion?
- Compare LA and Santa Ana airport congestion levels.
- What is the percentage of long-haul flights out of Anchorage airport?
- What is the unmet flight demand at SFO, and why?

…and follow-ups such as "re-rank with growth weighted more" or "what about passenger flights only?".

## Quick start (Windows PowerShell, macOS or Linux)

Requires [uv](https://docs.astral.sh/uv/), which installs Python 3.12 for you.

```powershell
uv sync
Copy-Item .env.example .env          # macOS/Linux: cp .env.example .env
uv run python -m etl.download        # public data, about 500 MB; BTS is slow, allow 15-30 min
uv run python -m etl.build_db        # builds data/airports.duckdb
uv run streamlit run app.py          # opens the chat at http://localhost:8501
```

### Choose the model (in `.env`)

| `LLM_PROVIDER` | Cost | What you need |
|---|---|---|
| `gemini` (default) | Free tier | A free key from [Google AI Studio](https://aistudio.google.com/apikey) in `GEMINI_API_KEY` |
| `claude` | Paid | `ANTHROPIC_API_KEY`, and `uv sync --extra claude` |

If the model is unavailable (no key, quota used up, network), the app says so in the chat and how to fix it; the leaderboard under "Try your own weights" still works without a model. No keys are stored in this repository, and every data source works without one.

## How it works

```
Public data ──► etl/download.py ──► etl/build_db.py ──► DuckDB ──► scoring/ (KPIs + score) ──► agent/tools.py ◄──► LLM ◄──► app.py (chat)
                                                                                          ▲
                                                         FAA NAS Status (live) ───────────┘
```

| Layer | Files | What it does |
|---|---|---|
| Data | `etl/` | Downloads BTS T-100 Segment (5 years), BTS On-Time Performance (12 months), OurAirports, Census county population; builds `data/airports.duckdb` |
| Scoring | `scoring/`, `weights.yaml` | Five KPIs → peer-group percentiles → weighted Investment Opportunity Score (0-100), feasibility penalties, confidence, sensitivity check |
| Tools | `agent/tools.py`, `agent/live.py` | 9 functions the model can call; each returns data + sources + data period + caveats |
| Agent | `agent/loop.py`, `agent/prompts.py`, `agent/grounding.py` | Tool-calling loop (Gemini or Claude) with conversation memory; every figure in an answer is checked against tool output |
| UI | `app.py` | Chat with voice input, evidence panel for the last answer, collapsed "Try your own weights" leaderboard |

### Investment Opportunity Score

| KPI | Measure | Weight |
|---|---|---|
| Demand growth | 3-year growth rate and passengers added (not rated under 10K base passengers) | 25 |
| Congestion | Taxi-out, % departures 15+ min late, NAS (airport/airspace) cancellation rate, airline ops per runway | 25 |
| Capacity utilization | Load factor (passengers ÷ seats) | 20 |
| Scale | log of annual departing passengers | 15 |
| Catchment growth | Population change within 60 miles since 2020 | 15 |

Each KPI becomes a percentile within the airport's FAA hub-size peer group, weights are applied, and hand-curated feasibility penalties (e.g. SNA's curfew and passenger cap) are subtracted. Rankings are made within each hub tier, because scores are relative to peers. To choose one airport across tiers ("Boston or Bradley?"), the agent shortlists each tier's leaders and orders them by an absolute measure: passengers added over 3 years by default, or the seat gap or passenger count. Weights are editable in `weights.yaml`, in the app's "Try your own weights" section, or by asking the agent.

## Tests

```powershell
uv run pytest                                            # unit + integration tests (no model needed)
uv run python -m tests.eval_questions --provider gemini  # the exam questions end to end, live model
```

## Data sources

- BTS T-100 Segment, all carriers: [transtats.bts.gov](https://www.transtats.bts.gov/Tables.asp?QO_VQ=EEE)
- BTS Reporting Carrier On-Time Performance: [transtats.bts.gov](https://www.transtats.bts.gov/PREZIP/)
- OurAirports: [ourairports.com/data](https://ourairports.com/data/)
- US Census county population estimates and gazetteer: [census.gov](https://www.census.gov/programs-surveys/popest.html)
- FAA NAS Status (live): [nasstatus.faa.gov](https://nasstatus.faa.gov/)
