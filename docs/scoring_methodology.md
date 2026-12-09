# Scoring methodology

Part of the [design document](../DESIGN.md). Code: `scoring/kpis.py`, `scoring/rank.py`, `weights.yaml`.

## Universe

US airports with at least 10,000 *scheduled* departing passengers in the window (FAA's threshold for primary commercial service): 395 airports. Counting scheduled service only keeps charter-only and business-jet airports (e.g. Scottsdale, Teterboro) out of the ranking.

## KPIs

| KPI | Definition | Weight |
|---|---|---|
| Demand growth | Mean of the percentiles of: 3-year CAGR of departing passengers and passengers added over 3 years. Not rated when the base year had under 10,000 passengers ("new service") | 25 |
| Congestion | Mean percentile of avg taxi-out, % departures 15+ min late, NAS (airport/airspace) cancellation rate, and airline ops per runway. Weather and airline cancellations are left out: they don't signal a capacity shortage | 25 |
| Capacity utilization | Load factor = passengers ÷ seats on passenger-configured flights | 20 |
| Scale | log10 of annual departing passengers | 15 |
| Catchment growth | Population change within 60 miles since 2020 | 15 |

## Score

Each KPI becomes a percentile (0–100). Every percentile, scale included, is taken **within the airport's hub-size peer group**, so a medium hub is compared with medium hubs, not with LAX.

Scale and passengers added used to be compared nationally. Once rankings moved within tiers, that made them near-constant inside a tier: every large hub sat at the 93rd–100th national percentile, so the 15% scale weight moved a score by about one point. Within the tier, scale spreads across the full 0–100 range and its weight actually moves a rank. Absolute size now enters where it belongs: in the choice across tiers (below).

```
score = Σ weight_k × percentile_k / Σ weight_k (over KPIs with data) − feasibility penalty
```

- **Missing data** is left out and the remaining weights re-normalized, instead of counting as zero. Small airports often lack on-time data (only large carriers report), so their congestion relies on runway use alone.
- **Feasibility penalties** (curated, in `weights.yaml`) subtract points where expansion is capped by rule or geography regardless of demand: SNA (curfew and court-settled passenger cap), DCA and LGA (perimeter rules and slots), BOS and SAN (site constraints), JFK and EWR (peak-hour slots). These are labeled as assumptions in every answer that uses them.
- **Custom weights.** An analyst (or the model, on a follow-up such as "weight growth more") can pass any relative weights; KPIs left out get 0. Answers that use them say so.
- **Confidence:** high = all KPIs present and 10+ months of on-time data; medium = one KPI missing or fewer on-time months; low = two or more missing.
- **Sensitivity:** every ranking within tiers (`rank_airports`) is recomputed under two alternative weightings (growth-heavy, congestion-heavy). If the top 3 changes, the answer says the ranking is weight-sensitive.

## Rankings are made within each hub tier

Tiers are large, medium and small; nonhubs are included only when asked for. Because the score is relative to peers, a 78 for a nonhub and a 62 for a large hub are not comparable.

An earlier version sorted all tiers together. National scale at 15% weight was not enough to stop Bangor (0.5M passengers) ranking above Boston (21M) in New England. Answers now read "BOS leads the large hubs; BDL the medium hubs; PWM and PVD the small hubs".

## Choosing one airport across tiers

An investor's first question is often "which one?" (or "Boston or Bradley?"). Scores can't answer it, because they are relative to each tier. `shortlist_across_tiers` does it in two steps:

1. **Quality for its size:** keep the top 3 airports of each tier by score (or the airports asked about).
2. **Size of the opportunity:** order that shortlist by an absolute measure that is comparable across tiers. The default is **passengers added over 3 years** (demand a renovation must absorb). The alternatives are the **seat gap** (seats needed to bring load factor to 80%: demand the current schedule turns away) and **passengers in the last 12 months**.

The tool reports the pick under each measure and whether they agree. Nationally they don't: ORD leads on passengers added (+7.1M) and DFW on the seat gap (1.1M seats), and the answer says so. For Boston or Bradley, BOS wins on every measure. The rule is an assumption, stated in every answer that uses it; T-100 counts connecting passengers, which inflates connecting hubs such as DFW and ATL.

**Known limits of the pick:**

- **It is size-led by design.** Among each tier's leaders, the biggest absolute opportunity wins, so the pick is the region's large hub in 7 of the 8 named regions (the Pacific Northwest, which has no large hub, picks PDX). That matches the question an investor asks ("where does the money serve the most passengers?"). Gating the shortlist on national tier rank would make the score count more, but would drop BOS (#10 of 30 large hubs) from New England, a worse answer.
- **Passengers added may include pandemic recovery.** Growth is measured against Sep 2022 – Aug 2023. ORD's +7.1M leads the country but its seat gap is 0 (its planes aren't full), which suggests recovery more than unmet demand. Without 2019 data the two can't be separated, so the answer reports the seat-gap pick (DFW) alongside and the tool states the caveat.
- **The score is not shown in the shortlist**, only each airport's US rank in its tier ("10 of 30 US large hubs"), so an answer can't compare scores across tiers.
- **Same-tier choices** ("BOS or JFK") use the normal ranking instead: their scores are directly comparable.

## Data fix: airport code changes

Palm Beach International changed its code from PBI to DJT during the data window. BTS kept PBI for 11 of 12 months, and OurAirports lists only DJT, so the join silently dropped a 4M-passenger medium hub. `CODE_ALIASES` in `scoring/kpis.py` maps retired codes to current ones before aggregating; the old code still works in questions, and a test fails if any T-100 origin with 10K+ scheduled passengers joins no airport.

## Supporting metrics (asked about, not scored)

- **Long-haul share:** the share of departures on segments of 3,000+ miles, reported for all flights and for passenger flights separately. The threshold is an argument, so the agent can rerun it at 2,500 miles when asked. Anchorage shows why both are needed: about 29% of all its departures are long-haul but under 3% of passenger flights, because ANC is a major cargo hub.
- **Unmet demand:** not directly observable, so the agent reports proxies: load factor vs peers, fullest routes, delay and cancellation rates, ops per runway, growth, and a *seat gap* (extra seats needed to bring load factor to 80%). It labels these as proxies and keeps background explanations (e.g. runway layout, fog) separate from computed facts.
