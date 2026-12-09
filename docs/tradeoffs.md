# Key trade-offs

Part of the [design document](../DESIGN.md).

| Decision | Gain | Cost |
|---|---|---|
| Public endpoints pulled in one batch, not per question | Reproducible, fast answers and a deterministic score; no outside service to fail mid-answer | Data lags about 3 months (BTS publication delay); first setup takes 15-30 min; can't answer "what's happening today" |
| Percentiles within peer groups instead of absolute values | Fair comparisons across airport sizes; robust to outliers (e.g. a tiny airport growing 400%) | The score is relative: a high score means "strong signals for its size" |
| Transparent weighted sum instead of a fitted model | Explainable and adjustable by the analyst | Weights are judgment, not learned |
| Free Gemini tier, one model only | Free to run and review; less code to maintain | Free-tier rate limits and a weaker model than paid options |
| Streamlit instead of a custom web front end | Chat, voice and an evidence panel in a few hundred lines | Less design control |
| Proxies for unmet demand | Honest, explainable stand-ins | Not true demand |

## Details

- **Batch pulls from public endpoints.** `etl/download.py` fetches BTS TranStats, OurAirports and Census data programmatically (no keys). BTS publishes bulk monthly files, not a query API, and ranking needs every airport (for the percentiles). Fetching per question would download the same files more slowly. A live FAA delay-status tool was removed on purpose: today's ground stops say nothing about whether a 10-year renovation pays off, and it made answers change minute to minute.
- **Percentiles within peers.** Because the score is relative, rankings are shown per hub tier. Absolute size comes back in where it is comparable: choosing one airport across tiers orders the tier leaders by passengers added (or seat gap, or passengers), and says when the measures disagree.
- **Weighted sum.** There is no labeled "profitable renovation" outcome to train on. The sensitivity check exposes how much the ranking depends on the weights, and backtesting against airports that did expand is the next step for calibrating them.
- **Provider.** Gemini's free tier keeps the project free. A paid Claude option was removed because nothing exercised it; the provider-neutral tool schemas keep a swap to one small class. An earlier keyword-routing mode (no model) was removed: it handled only the phrasings it was written for, and a clear "add a key" message is more honest than a brittle fallback.
- **Unmet demand.** True demand (searches, turned-away bookings) isn't public; load factors, delays and a seat gap stand in for it.
