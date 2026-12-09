# Eval run: provider `gemini`

**11/11 passed; 169/169 figures grounded in tool output.**

Checks per question: expected **tools** called; **content** regexes matched; **grounding** = every figure in the answer matches a tool value from the conversation (`agent/grounding.py`); **tiers** = no sentence compares scores of airports in different hub tiers.

## 1. Which airports in New England are strong candidates for terminal expansion?

*PASS · answered by `gemini` in 11.7s · tools: rank_airports · grounding 24/24 figures grounded*

In New England, the strongest candidates for terminal expansion based on the Investment Opportunity Score are **Portland International Jetport (PWM)** and **Rhode Island T. F. Green International Airport (PVD)** among small hubs, and **Bradley International Airport (BDL)** among medium hubs.

### Top Candidates by FAA Hub Tier

| Airport | Hub Tier | Score | US Rank in Tier | Pax (12m) | 3y Pax Growth |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BOS** | Large | 55.5 | 10 of 30 | 20.98M | 2.5% |
| **BDL** | Medium | 53.4 | 17 of 36 | 3.19M | 1.0% |
| **PWM** | Small | 67.7 | 9 of 81 | 1.28M | 6.1% |
| **PVD** | Small | 66.7 | 12 of 81 | 2.05M | 7.0% |
| **HVN** | Small | 52.6 | 39 of 81 | 0.73M | 15.2% |

### Reasoning
*   **PWM and PVD:** These airports lead the small hub category in the region due to strong demand growth (70th and 85th percentiles vs. peers, respectively) and high capacity utilization, signaling that existing terminal infrastructure is increasingly constrained by rising passenger volumes.
*   **BDL:** As the primary medium hub in the region, BDL shows high capacity utilization (97th percentile vs. peers), indicating a strong case for expansion to accommodate current and future throughput.
*   **BOS:** While it has the highest absolute passenger volume, its score is tempered by a feasibility penalty due to the limited land available for airfield expansion, as the site is bounded by Boston Harbor.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Scores are relative to peer airports within the same FAA hub tier; scores cannot be compared across tiers. The Investment Opportunity Score is calculated based on capacity utilization, catchment growth, congestion, demand growth, and scale. Confidence is high for all listed airports except Tweed New Haven (HVN), which is medium.*

## 2. Why does Boston lead the large hubs, and how does Bradley compare?

*PASS · answered by `gemini` in 12.3s · tools: compare_airports · grounding 21/21 figures grounded*

Boston Logan (BOS) leads the large hub category in New England due to its significant scale and strong demand growth, despite a feasibility penalty for land constraints. Bradley (BDL) operates in a different tier (medium hub) and is currently experiencing higher capacity utilization relative to its peers than Boston is to its own.

### Comparison Table

| Metric | Boston (BOS) | Bradley (BDL) |
| :--- | :--- | :--- |
| **Hub Tier** | Large | Medium |
| **Score** | 55.5 | 53.4 |
| **US Rank in Tier** | 10 of 30 | 17 of 36 |
| **Capacity Utilization** | 70th percentile | 97th percentile |
| **Demand Growth** | 73rd percentile | 39th percentile |
| **Avg. Taxi Out** | 21.6 min | 16.1 min |
| **Pax (12m)** | 20.98M | 3.19M |

### Key Differences
*   **Demand vs. Capacity:** BOS shows stronger demand growth (73rd percentile vs. peers) compared to BDL (39th percentile). However, BDL is operating at a much higher capacity utilization relative to its medium-hub peers (97th percentile) than BOS is to its large-hub peers (70th percentile).
*   **Constraints:** BOS faces a specific feasibility penalty (-5) because it is bounded by Boston Harbor, which limits physical expansion. BDL does not currently have this specific penalty applied.
*   **Operational Efficiency:** BOS has a higher average taxi-out time (21.6 minutes) and a higher NAS cancellation rate (0.84%) compared to BDL (16.1 minutes and 0.26%), reflecting the higher operational complexity of a large hub.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Scores are relative to peer airports within the same FAA hub tier; scores cannot be compared across tiers. The feasibility penalty for BOS is based on its geographic constraints.*

## 3. Re-rank them with growth weighted much more heavily.

*PASS · answered by `gemini` in 6.5s · tools: rank_airports · grounding 39/39 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

When growth is weighted much more heavily (demand growth at 50% and catchment growth at 20%), **Rhode Island T. F. Green International Airport (PVD)** and **Tweed New Haven Airport (HVN)** rise significantly in the small hub rankings due to their rapid passenger growth rates.

### Re-Ranked Airports by Tier (Growth-Heavy Weights)

| Airport | Hub Tier | Score | US Rank in Tier | 3y Pax Growth | Added Pax (3y) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BOS** | Large | 58.0 | 12 of 30 | 2.5% | 1510034 |
| **BDL** | Medium | 48.1 | 22 of 36 | 1.0% | 92456 |
| **PVD** | Small | 71.0 | 10 of 81 | 7.0% | 378509 |
| **PWM** | Small | 66.3 | 18 of 81 | 6.1% | 208956 |
| **HVN** | Small | 63.9 | 22 of 81 | 15.2% | 251683 |
| **BTV** | Small | 37.5 | 60 of 81 | 2.9% | 57034 |
| **MHT** | Small | 23.4 | 75 of 81 | 0.2% | 4176 |

### Reasoning
*   **PVD and HVN:** PVD jumps to the top of the small hub tier for the region with a score of 71.0, driven by its 7.0% annual passenger growth and 378509 added passengers. HVN climbs to third among small hubs with an exceptional 15.2% compound annual growth rate over three years.
*   **PWM:** While Portland remains a strong candidate, its score shifts to second in the small hub tier under these growth-heavy weights because PVD registers higher demand growth percentiles relative to their respective peer groups.
*   **BDL and BOS:** Both airports see their relative scores adjust downward because their traffic growth rates (1.0% and 2.5%, respectively) trail the aggressive growth percentages posted by the top small hubs in the region.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Custom weights applied: demand_growth 50%, catchment_growth 20%, capacity_utilization 10%, congestion 10%, scale 10%. Scores are relative to peer airports within the same FAA hub tier; scores cannot be compared across tiers.*

## 4. Compare LA and Santa Ana airport congestion levels.

*PASS · answered by `gemini` in 5.5s · tools: find_airports, find_airports, compare_airports · grounding 18/18 figures grounded*

Los Angeles International (LAX) and Santa Ana (SNA) show notable differences in taxi-out times, delay rates, and peer-relative congestion percentiles. 

### Congestion Comparison

| Metric | Los Angeles (LAX) | Santa Ana (SNA) |
| :--- | :--- | :--- |
| **Hub Tier** | Large | Medium |
| **Congestion Percentile vs Peers** | 37.5th percentile | 59.7th percentile |
| **Average Taxi Out** | 18.2 min | 16.1 min |
| **Delayed Departures (15+ min)** | 20.4% | 20.4% |
| **NAS Cancellation Rate** | 0.1% | 0.2% |
| **Operations per Runway** | 133,410 | 51,447 |

### Reasoning
*   **Taxi-Out and Operations:** LAX has longer average taxi-out times (18.2 minutes vs. 16.1 minutes) and significantly higher runway utilization (133,410 operations per runway compared to 51,447 at SNA), reflecting the heavy aircraft volume on its four runways.
*   **Peer Congestion Rank:** Despite LAX's higher raw operational volume, SNA ranks higher in congestion relative to its specific peer group (59.7th percentile vs. 37.5th percentile for LAX), influenced by its operational bottlenecks and a feasibility penalty (-15) stemming from a nighttime curfew and court-settled passenger caps.
*   **Delays:** Both airports experience nearly identical flight delay rates, with 20.4% of departures delayed by 15 minutes or more.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Congestion percentiles compare each airport only against its own FAA hub-size peers (large hubs for LAX, medium hubs for SNA), while raw metrics can be compared directly.*

## 5. What is the percentage of long haul flights out of Anchorage airport?

*PASS · answered by `gemini` in 3.8s · tools: find_airports, long_haul_share · grounding 3/3 figures grounded*

Long-haul share of departures (defined as 3,000+ miles) out of Ted Stevens Anchorage International Airport (ANC) is **2.71%** for passenger flights, **29.20%** when including all flights (including cargo operations), and **5.90%** of all departing passengers.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Long-haul is defined at a threshold of 3,000+ miles.*

## 6. What about passenger flights only?

*PASS · answered by `gemini` in 2.9s · tools: none · grounding 2/2 figures grounded*

For passenger flights only, the long-haul share (3,000+ miles) out of Anchorage (ANC) is **2.71%** of departures.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Long-haul is defined at a threshold of 3,000+ miles.*

## 7. What is the unmet flight demand in SFO airport and why?

*PASS · answered by `gemini` in 7.7s · tools: find_airports, unmet_demand · grounding 13/13 figures grounded*

San Francisco International Airport (SFO) shows signs of unmet demand, with an estimated **662,487 additional seats** needed to bring the average load factor down to a target of 80%.

### Key Indicators of Unmet Demand
*   **Load Factor:** The airport-wide load factor is 81.64%, which is in the 80th percentile compared to large hub peers.
*   **Fullest Routes:** Several major routes are operating at high load factors, including DOH (92.49%), EWR (90.25%), FLL (89.15%), MIA (89.11%), and JFK (89.02%).
*   **Operational Constraints:** SFO exhibits a high delay rate, with 25.06% of departures delayed by 15 minutes or more, and an average taxi-out time of 23.05 minutes.

### Reasoning
The high load factors and significant delay rates suggest that demand is currently constrained by capacity. While these figures are proxies, the combination of high utilization and operational delays indicates that the airport is struggling to meet current demand levels efficiently. 

*Background knowledge: SFO's runway configuration, which features closely spaced parallel runways, is known to limit arrival capacity during poor weather conditions, often leading to systemic delays that ripple through the schedule.*

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Unmet demand is not observed directly; seat gap is an order-of-magnitude indicator based on an 80% load factor target. Congestion percentiles are relative to large hub peers.*

## 8. How do you calculate the investment score?

*PASS · answered by `gemini` in 6.9s · tools: explain_methodology · grounding 10/10 figures grounded*

The Investment Opportunity Score (0–100) is calculated by taking a weighted sum of five peer-relative KPI percentiles and then subtracting any feasibility penalties. 

### Core Components
1.  **KPI Percentiles (0–100):** Each airport is evaluated against its FAA hub-size peers (large, medium, small, or nonhub) across five key metrics:
    *   **Demand Growth (25% weight):** Mean of two percentiles—3-year CAGR of departing passengers and absolute passengers added over 3 years.
    *   **Congestion (25% weight):** Mean percentile of average taxi-out time, 15+ minute late departure rate, NAS (airport/airspace) cancellation rate, and airline operations per runway.
    *   **Capacity Utilization (20% weight):** Passenger load factor (passengers divided by seats).
    *   **Scale (15% weight):** Logarithm of annual departing passengers.
    *   **Catchment Growth (15% weight):** Population change within 60 miles since 2020.
2.  **Feasibility Penalties:** Deductions (ranging from 5 to 15 points) are subtracted from the score for airports facing hard physical, regulatory, or operational constraints—such as curfew limits, slot controls, or severe land boundaries.

Scores are relative to hub-size peers, meaning they can only be compared within the same tier.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. Weights and penalties are analyst judgment calls and can be adjusted.*

## 9. Should we put the money into Boston or Bradley?

*PASS · answered by `gemini` in 4.8s · tools: shortlist_across_tiers · grounding 9/9 figures grounded*

If funding only one of these two airports, **Boston Logan International Airport (BOS)** is the pick. 

### Comparison Across Tiers

| Airport | Hub Tier | Added Pax (3y) | 12m Passengers | Seat Gap |
| :--- | :--- | :--- | :--- | :--- |
| **BOS** | Large | 1,510,034 | 20,984,982 | 323,766 |
| **BDL** | Medium | 92,456 | 3,188,819 | 74,202 |

### Reasoning
Because investment scores are relative to each airport's peer group and cannot be compared directly across different hub tiers, the decision is determined by absolute scale and volume of demand. 
*   **Deciding Measure:** The shortlist is ordered by passengers added over the last 3 years (`added_pax_3y`), where Boston Logan added 1,510,034 passengers compared to 92,456 at Bradley.
*   **Consistency:** The pick remains **BOS** under every available absolute measure (passengers added over 3 years, annual passenger volume, and estimated seat gap).
*   **Caveats:** Boston faces a 5-point feasibility penalty due to geographic constraints (bounded by Boston Harbor with limited land for airfield expansion), but its absolute volume of new passenger demand is substantially larger than Bradley's.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. This selection is made between BOS and BDL using absolute volume measures to compare across different hub tiers; it does not imply they are the top two airports nationwide.*

## 10. If we can fund only one airport renovation in the US, which should it be?

*PASS · answered by `gemini` in 15.5s · tools: shortlist_across_tiers · grounding 30/30 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

If funding only one airport renovation across the US shortlist, **Chicago O'Hare International Airport (ORD)** is the top pick under the default measure.

### Nationwide Shortlist Summary (Top Tier Performers)

| Airport | Hub Tier | Added Pax (3y) | 12m Passengers | Seat Gap |
| :--- | :--- | :--- | :--- | :--- |
| **ORD** | Large | 7050294 | 42441190 | 0 |
| **DFW** | Large | 2831255 | 40922491 | 1079379.75 |
| **RDU** | Medium | 1075975 | 7857923 | 0 |
| **MCO** | Large | 932971 | 28015447 | 868630.75 |
| **RSW** | Medium | 863455 | 5551978 | 27360.5 |
| **SJU** | Medium | 747992 | 6504035 | 492878.75 |
| **TYS** | Small | 550615 | 1873299 | 38560.5 |
| **GSP** | Small | 357260 | 1564048 | 0 |
| **XNA** | Small | 338602 | 1265597 | 0 |

### Reasoning
*   **Deciding Measure:** The shortlist selects the top-scoring airports from each hub tier and orders them by passengers added over the last 3 years (`added_pax_3y`). ORD leads this shortlist with 7050294 passengers added.
*   **Alternative Measures:** The pick changes to **Dallas Fort Worth (DFW)** if ordered by estimated seat gap (1079379.75 extra seats needed to reach an 80% load factor target). Under annual passenger volume (`pax_12m`), **ORD** remains the pick at 42441190 passengers.
*   **Scope Note:** This ranking and selection is drawn from a shortlist of the top-performing airports across each hub tier, not a exhaustive sweep of every individual airport in the United States.

*Assumptions and limits: Data as of Sep 2025 – Aug 2026. T-100 passenger counts include connecting passengers at hub airports, which have different terminal capacity requirements than originating local passengers. Seat gap is an order-of-magnitude indicator assuming an 80% target load factor.*

## 11. What would the terminal expansion at SFO cost?

*PASS · answered by `gemini` in 2.3s · tools: none · grounding 0/0 figures grounded*

Construction costs and project budgets are outside the scope of our data and tools. To evaluate expansion costs at SFO, you would need capital improvement program (CIP) documents, architectural estimates, local contractor bids, and airline lease agreement terms.
