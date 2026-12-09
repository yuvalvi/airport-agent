# Design: Airport Investment Intelligence Agent

## 1. Problem and scope

The firm invests in US airport modernization. The agent should point analysts to airports where a renovation that adds flight and passenger capacity is most likely to pay off, and let them question the answer.

I read "profitable renovation" as **strong, growing demand pressing against limited capacity**: an airport whose planes are full, whose traffic is growing, whose airfield is busy and whose region is growing will fill new capacity. The agent ranks and compares airports on those demand-side signals.

**Out of scope** (and the agent says so when asked): construction cost, airport revenue and financials, financing, airline lease terms, gate counts and FAA forecasts. These would be the next data to add (section 7).

## 2. Architecture

```
                 batch, once                                           at question time
BTS T-100 ─┐                                                    ┌──────────────────────────┐
BTS On-Time├─► etl/download.py ─► etl/build_db.py ─► DuckDB ──► │ scoring/  (KPIs, score)  │
OurAirports│                                                    │ agent/tools.py (8 tools) │
Census    ─┘                                                    └────────────┬─────────────┘
                                                                             │ JSON: data, source, as_of, caveats
                                                                            LLM (Gemini)
                                                                             │
                                                                  app.py (Streamlit chat, voice)
```

- **Data layer.** `etl/download.py` pulls the data programmatically from public, keyless endpoints (BTS TranStats, OurAirports, US Census) and `etl/build_db.py` loads it into a single DuckDB file. It runs as a batch rather than per question: BTS publishes bulk monthly files, not a query API, and ranking needs every airport (percentiles), so per-question fetching would download the same files more slowly. Every answer comes from that database, so it can be reproduced. Live FAA delay status was left out on purpose: today's delays say nothing about whether a renovation pays off.
- **Scoring layer.** Pure Python and SQL. Same inputs, same outputs; unit-tested.
- **Tool layer.** Eight functions the model can call. Each returns the data plus its sources, data period and caveats, so the model always has the provenance it must quote.
- **Agent layer.** A tool-calling loop with conversation memory. The model is Gemini (free tier); the tool schemas are provider-neutral, so another model would be one small class. If no model is available, the chat says so and how to fix it; it does not guess.
- **UI.** Streamlit chat with an evidence panel showing every tool call behind the last answer, and voice input. Custom weights are set by asking the agent ("weight growth more").

## 3. Data

| Source | Used for | Window |
|---|---|---|
| BTS T-100 Segment, all carriers (domestic + international) | Passengers, seats, departures, distance, service class | Latest 12 months (Sep 2025 – Aug 2026) and the same months 3 years earlier |
| BTS Reporting Carrier On-Time Performance | Taxi-out, delays, cancellations | Same 12 months |
| OurAirports | Codes, location, state, runways | Current |
| Census county population estimates + county centroids | Population within 60 miles | 2020 vs 2025 |

Deliberate substitutions: FAA's annual enplanement spreadsheets and ATADS operations counts have no stable programmatic download, so hub size is computed from T-100 passengers using FAA's own thresholds (≥1% of US passengers = large hub, 0.25–1% medium, 0.05–0.25% small), and operations per runway use T-100 airline departures. The trade-off: general aviation and military operations are not counted.

## 4. Scoring methodology

→ **[docs/scoring_methodology.md](docs/scoring_methodology.md)**

In short: 395 airports with 10K+ scheduled passengers, five KPIs (demand growth 25, congestion 25, capacity utilization 20, scale 15, catchment growth 15), each a percentile within its hub tier, combined as a weighted mean minus a curated feasibility penalty. Rankings are per hub tier, with a confidence label and a sensitivity check under two alternative weightings. A choice across tiers ("which one?") shortlists the tier leaders and orders them by an absolute measure such as passengers added.

## 5. Where and how AI is used

→ **[docs/ai_usage.md](docs/ai_usage.md)**

In short: code computes every number; the LLM understands the question, picks tools and explains the results. A grounding check verifies that every figure in an answer matches a tool value, with one repair pass.

## 6. Key trade-offs

→ **[docs/tradeoffs.md](docs/tradeoffs.md)**

In short: database-only data (no live calls), peer percentiles over absolute values, a transparent weighted sum over a fitted model, a free swappable LLM, Streamlit over a custom front end, and honest proxies for unmet demand.

## 7. Limitations and next steps

- Add cost and revenue: FAA CATS airport financial reports, capital improvement plans.
- Add capacity: gate counts and terminal size, FAA Terminal Area Forecasts, runway capacity (ASPM) data.
- Add fares (BTS DB1B) as a demand-strength signal: high fares on full routes indicate unmet demand.
- Replace the 60-mile radius with drive-time catchments, and split overlapping catchments (e.g. LAX/SNA/BUR).
- Backtest the score against airports that did expand, to calibrate the weights.
- Add 2019 traffic as a pre-pandemic baseline, so growth separates recovery from new demand (ORD's +7.1M is likely partly recovery).
- The cross-tier pick is size-led by design; an analyst who wants the score to weigh more can shortlist fewer airports per tier or pick the seat-gap measure.
