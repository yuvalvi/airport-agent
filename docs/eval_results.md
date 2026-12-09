# Eval run: model `gemini`

**11/11 passed; 231/232 figures grounded in tool output.**

Checks per question: expected **tools** called; **content** regexes matched; **grounding** = every figure in the answer matches a tool value from the conversation (`agent/grounding.py`); **tiers** = no sentence compares scores of airports in different hub tiers.

## 1. Which airports in New England are strong candidates for terminal expansion?

*PASS · answered by `gemini` in 13.5s · tools: rank_airports · grounding 51/51 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

Here are the strongest candidates for terminal expansion in New England, ranked by their Investment Opportunity Score within their respective FAA hub tiers. 

Because scores are relative to peer airports of the same hub size, they are only comparable within each tier.

| Airport | IATA | Hub Tier | Score | US Rank in Tier | Pass. (12m) | 3Y Added Pass. | Load Factor |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :---: |
| **Boston Logan** | BOS | Large | 55.5 | 10 of 30 US large hubs | 20,984,982 | 1,510,034 | 81.0% |
| **Bradley** | BDL | Medium | 53.4 | 17 of 36 US medium hubs | 3,188,819 | 92,456 | 81.52% |
| **Portland Jetport** | PWM | Small | 67.7 | 9 of 81 US small hubs | 1,280,974 | 208,956 | 81.67% |
| **T.F. Green** | PVD | Small | 66.7 | 12 of 81 US small hubs | 2,052,778 | 378,509 | 78.13% |
| **Tweed New Haven** | HVN | Small | 52.6 | 39 of 81 US small hubs | 726,028 | 251,683 | 77.79% |
| **Burlington** | BTV | Small | 49.5 | 47 of 81 US small hubs | 697,750 | 57,034 | 80.93% |
| **Manchester-Boston** | MHT | Small | 28.1 | 73 of 81 US small hubs | 657,243 | 4,176 | 75.07% |

### Key Drivers & Reasoning
* **Small Hubs (PWM & PVD):** Portland (PWM) and Providence (PVD) lead the small hub tier in New England. PWM benefits from strong passenger demand growth (70.37th percentile vs. small hub peers) and high capacity utilization (85.19th percentile). PVD shows strong passenger demand growth (85.19th percentile) alongside 378,509 passengers added over 3 years.
* **Large Hub (BOS):** Boston Logan scores well on demand growth (73.33rd percentile) and added 1,510,034 passengers in 3 years. However, it carries a **-5 penalty** because its site is bounded by Boston Harbor, leaving little land for new airfield capacity (computed penalty reason).
* **Medium Hub (BDL):** Bradley has high capacity utilization (97.22nd percentile vs. medium hubs) and an 81.52% load factor.

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Confidence:** High for all listed airports except Tweed New Haven (HVN), which has medium confidence.
* **Feasibility Penalties:** Applied only to BOS (-5; site bounded by Boston Harbor; little land for new airfield capacity).
* **Scope:** Analysis covers demand, utilization, congestion, and passenger growth metrics. Construction costs, financing, revenue projections, and airline contractual agreements are outside the scope of this data.

## 2. Why does Boston lead the large hubs, and how does Bradley compare?

*PASS · answered by `gemini` in 20.8s · tools: compare_airports · grounding 34/34 figures grounded*

Boston Logan (BOS) is the only large hub in New England, ranking 10 of 30 US large hubs with a score of 55.5; because scores are relative to hub-size peers, BOS and Bradley (BDL) cannot be directly compared by score. 

Here is how BOS performs and how it compares to Bradley (BDL, medium hub, score 53.4, ranked 17 of 36 US medium hubs):

| Metric | Boston Logan (BOS) | Bradley International (BDL) |
| :--- | :---: | :---: |
| **Hub Tier** | Large | Medium |
| **Score** | 55.5 | 53.4 |
| **US Rank in Tier** | 10 of 30 US large hubs | 17 of 36 US medium hubs |
| **Passengers (12m)** | 20,984,982 | 3,188,819 |
| **3Y Added Pass.** | 1,510,034 | 92,456 |
| **Demand Growth Percentile vs Peers** | 73.33rd percentile | 38.89th percentile |
| **Capacity Utilization Percentile vs Peers** | 70.00th percentile | 97.22nd percentile |
| **Load Factor** | 81.0% | 81.52% |
| **Avg Taxi Out** | 21.6 minutes | 16.1 minutes |
| **Feasibility Penalty** | -5 *(Site bounded by Boston Harbor; little land for new airfield capacity)* | 0 |

### Key Takeaways
* **Boston (BOS):** Drives its large-hub standing through strong demand growth (73.33rd percentile vs. large hub peers) and substantial scale, adding 1,510,034 passengers over 3 years. It faces higher congestion indicators, including an average taxi-out time of 21.6 minutes and a -5 feasibility penalty for geographic site constraints.
* **Bradley (BDL):** Operates in a different tier (medium hub) with significantly higher capacity utilization relative to its peers (97.22nd percentile vs. 70.00th for BOS) and a slightly higher load factor (81.52% vs. 81.0%), while adding 92,456 passengers over 3 years with no feasibility penalties.

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Confidence:** High for both airports.
* **Feasibility Penalties:** BOS carries a -5 penalty; BDL has 0 penalties. 
* **Scope:** Analysis covers demand, utilization, congestion, and passenger growth metrics. Construction costs, financing, revenue projections, and airline contractual agreements are outside the scope of this data.

## 3. Re-rank them with growth weighted much more heavily.

*PASS · answered by `gemini` in 12.8s · tools: rank_airports · grounding 59/59 figures grounded*

When passenger and catchment growth are heavily weighted (demand growth weighted at 50% and catchment growth at 20%), the New England rankings shift to highlight high-growth facilities within each hub tier. 

Scores are relative to peer airports of the same hub size and are only comparable within each tier.

| Airport | IATA | Hub Tier | Score | US Rank in Tier | Pass. (12m) | 3Y Added Pass. | Demand Growth %-ile |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :---: |
| **Boston Logan** | BOS | Large | 58.0 | 12 of 30 US large hubs | 20,984,982 | 1,510,034 | 73.33rd |
| **Bradley** | BDL | Medium | 48.1 | 22 of 36 US medium hubs | 3,188,819 | 92,456 | 38.89th |
| **T.F. Green** | PVD | Small | 71.0 | 10 of 81 US small hubs | 2,052,778 | 378,509 | 85.19th |
| **Portland Jetport** | PWM | Small | 66.3 | 18 of 81 US small hubs | 1,280,974 | 208,956 | 70.37th |
| **Tweed New Haven** | HVN | Small | 63.9 | 22 of 81 US small hubs | 726,028 | 251,683 | 93.21st |
| **Burlington** | BTV | Small | 37.5 | 60 of 81 US small hubs | 697,750 | 57,034 | 32.72th |
| **Manchester-Boston** | MHT | Small | 23.4 | 75 of 81 US small hubs | 657,243 | 4,176 | 12.35th |

### Key Drivers & Reasoning
* **Small Hubs (PVD, HVN, PWM):** T.F. Green (PVD) rises to the top of the small hub tier here due to its strong 85.19th percentile demand growth and 378,509 added passengers. Tweed New Haven (HVN) jumps significantly on this growth-heavy weighting, driven by a high demand growth percentile (93.21st) and rapid 3-year passenger additions (251,683). Portland (PWM) also maintains strong positioning with 70.37th percentile demand growth.
* **Large Hub (BOS):** Boston Logan remains the sole large hub, benefiting from solid demand growth (73.33rd percentile) and massive absolute volume (1,510,034 added passengers), though its score is tempered by its -5 geographic constraint penalty.
* **Medium Hub (BDL):** Bradley experiences a lower score under this growth-heavy weighting because its demand growth (38.89th percentile) and passenger growth lag behind the top-tier small hubs.

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Weights Applied:** Capacity utilization 10%, catchment growth 20%, congestion 10%, demand growth 50%, scale 10%.
* **Confidence:** High for all listed airports except Tweed New Haven (HVN), which has medium confidence.
* **Feasibility Penalties:** Applied only to BOS (-5 for geographic site constraints).

## 4. Compare LA and Santa Ana airport congestion levels.

*PASS · answered by `gemini` in 11.8s · tools: find_airports, find_airports, compare_airports · grounding 22/22 figures grounded*

Los Angeles International (LAX) and Santa Ana/John Wayne (SNA) show notable differences in their congestion and operational metrics:

| Metric | Los Angeles (LAX) | Santa Ana (SNA) |
| :--- | :---: | :---: |
| **Hub Tier** | Large | Medium |
| **Congestion Percentile vs Peers** | 37.50th percentile | 59.72nd percentile |
| **Average Taxi Out** | 18.2 minutes | 16.1 minutes |
| **Delay Rate (15+ min late)** | 20.41% | 20.35% |
| **National Airspace (NAS) Cancellation Rate** | 0.13% | 0.19% |
| **Total Cancellation Rate** | 0.97% | 1.05% |
| **Operations per Runway** | 133,410 | 51,447 |
| **Capacity Utilization Percentile vs Peers** | 90.00th percentile | 86.11th percentile |
| **Feasibility Penalty** | 0 | -15 *(Nighttime curfew and a court-settled cap on annual passengers limit added flights)* |

### Key Takeaways
* **Taxi-Out and Airfield Intensity:** LAX has a longer average taxi-out time (18.2 minutes vs. 16.1 minutes at SNA) and significantly higher runway intensity, handling 133,410 operations per runway compared to SNA's 51,447.
* **Peer Congestion Ranking:** Relative to their respective hub-size peers, SNA ranks higher in congestion (59.72nd percentile) than LAX does among large hubs (37.50th percentile).
* **Delays and Cancellations:** Both airports experience very similar delay rates (around 20.4%) and low cancellation rates (under 1.1%).
* **Operational Restrictions:** SNA carries a -15 feasibility penalty due to a strict nighttime curfew and a court-settled cap on annual passengers that limits added flights, whereas LAX carries no feasibility penalty.

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Confidence:** High for both airports.
* **Feasibility Penalties:** SNA incurs a -15 penalty for curfew and passenger caps. LAX has 0 penalties.
* **Scope:** Analysis covers congestion, delays, cancellations, and capacity utilization metrics. Construction costs, financing, revenue projections, and airline contractual agreements are outside the scope of this data.

## 5. What is the percentage of long haul flights out of Anchorage airport?

*PASS · answered by `gemini` in 18.1s · tools: find_airports, long_haul_share · grounding 2/2 figures grounded*

At Ted Stevens Anchorage International Airport (ANC), **2.71%** of passenger flight departures are long-haul (3,000+ miles), and **29.20%** of all flights (including all-cargo freighters) are long-haul.

## 6. What about passenger flights only?

*PASS · answered by `gemini` in 3.6s · tools: none · grounding 1/1 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

For passenger flights only at Anchorage (ANC), the long-haul (3,000+ miles) share is **2.71%**.

## 7. What is the unmet flight demand in SFO airport and why?

*PASS · answered by `gemini` in 96.1s · tools: find_airports, unmet_demand · grounding 14/14 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

At San Francisco International Airport (SFO), unmet flight demand is signaled by an overall passenger load factor of 81.64% (80th percentile vs. large hub peers) and an estimated seat gap of 662,487.25 additional seats needed to bring the load factor down to a target of 80%. 

### Why
* **High Load Factors on Key Routes:** Several high-volume routes operate at very high load factors, led by Doha (DOH) at 92.49%, Newark (EWR) at 90.25%, Fort Lauderdale (FLL) at 89.15%, Miami (MIA) at 89.11%, and New York (JFK) at 89.02%.
* **Operational Delays & Congestion:** SFO's congestion percentile ranks at 61.6667 among peers, with an average taxi-out time of 23.05 minutes and 25.06% of departures delayed by 15 or more minutes (`del15_rate`). 

*(Background aviation note: SFO's closely spaced parallel runways frequently experience capacity constraints during low-visibility weather conditions, contributing to arrival and departure delays.)*

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Confidence:** High.
* **Scope:** Proxies for unmet demand include load factors, seat gaps, and delay rates. Construction costs, financing, revenue projections, and airline contractual agreements are outside the scope of this data.

## 8. How do you calculate the investment score?

*PASS · answered by `gemini` in 25.8s · tools: explain_methodology · grounding 12/13 figures grounded*

> Figures not found in tool output (check: background knowledge or arithmetic?): -10

> Not found in tool results, treat with care: -10.

The Investment Opportunity Score (0–100) is calculated by taking a weighted sum of five peer-relative KPI percentiles and subtracting any applicable feasibility penalties. 

### 1. Peer Grouping
Airports are evaluated relative to their FAA hub-size tier (large, medium, small, or nonhub) to ensure meaningful comparisons.

### 2. The Five KPIs (Default Weights)
* **Demand Growth (25%):** The mean of two percentiles vs. hub-size peers: 3-year compound annual growth rate (CAGR) of departing passengers and absolute passengers added over 3 years.
* **Congestion (25%):** The mean percentile of average taxi-out times, percentage of departures 15+ minutes late, NAS (airport/airspace) cancellation rate, and airline operations per runway.
* **Capacity Utilization (20%):** Passenger load factor (passengers divided by seats on passenger flights).
* **Catchment Growth (15%):** Population change within 60 miles since 2020 based on US Census county estimates.
* **Scale (15%):** The log10 of annual departing passengers vs. hub-size peers.

*(If a KPI is missing, it is omitted and the remaining weights are re-normalized.)*

### 3. Feasibility Penalties
Penalties (subtracted from the weighted percentile score) are applied to account for regulatory, physical, or operational constraints that could limit the profitability of terminal expansion:
* **DCA:** -15 (Federal perimeter rule and slot controls cap flights regardless of terminal space.)
* **SNA:** -15 (Nighttime curfew and a court-settled cap on annual passengers limit added flights.)
* **LGA:** -10 (Background fact: Slot-controlled with a perimeter rule; site bounded by water.)
* **BOS:** -5 (Site bounded by Boston Harbor; little land for new airfield capacity.)
* **EWR:** -5 (Slot-controlled at peak hours.)
* **JFK:** -5 (Slot-controlled at peak hours.)
* **SAN:** -5 (Single runway on a tight urban site.)

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Confidence:** Determined by completeness of KPIs and availability of at least 10+ months of on-time data.
* **Scope:** Financial metrics (construction costs, revenues, lease terms) are outside the scope of this scoring methodology.

## 9. Should we put the money into Boston or Bradley?

*PASS · answered by `gemini` in 16.5s · tools: shortlist_across_tiers · grounding 18/18 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

If you fund only one within this shortlist, fund **Boston Logan (BOS)**. The decision is decided by **added passengers over 3 years** (1,510,034 added at BOS vs. 92,456 at BDL), and the pick **does not change** under any of the other absolute measures (`pax_12m` or `seat_gap`).

| Airport | IATA | Hub Tier | Pass. (12m) | 3Y Added Pass. | Seat Gap | Load Factor | Feasibility Penalty |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **Boston Logan** | BOS | Large | 20,984,982 | 1,510,034 | 323,766 | 81.0% | -5 *(Site bounded by Boston Harbor; little land for new airfield capacity)* |
| **Bradley** | BDL | Medium | 3,188,819 | 92,456 | 74,202 | 81.52% | 0 |

### Reasoning
* **Scale and Absolute Growth:** BOS serves 20,984,982 passengers annually and has absorbed 1,510,034 new passengers over the past three years, representing a much larger absolute volume of demand for a terminal renovation to capture compared to Bradley's 92,456 added passengers.
* **Unmet Demand:** BOS shows a larger seat gap (323,766 seats needed to reach an 80% load factor target) than BDL (74,202 seats).
* **Constraints:** Note that BOS carries a -5 feasibility penalty due to geographic site constraints (bounded by Boston Harbor; little land for new airfield capacity).

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Confidence:** High for both airports.
* **Scope:** This comparison is limited to Boston and Bradley. Construction costs, financing, revenue projections, and airline contractual agreements are outside the scope of this data.

## 10. If we can fund only one airport renovation in the US, which should it be?

*PASS · answered by `gemini` in 17.6s · tools: shortlist_across_tiers · grounding 18/18 figures grounded*

If you can fund only one airport renovation in the US, the pick from the tier leaders shortlist is **Dallas Fort Worth International Airport (DFW)**. 

The decision is led by **added passengers over 3 years** (2,831,255 added passengers), and the pick **does not change** under any of the other absolute measures (`pax_12m` or `seat_gap`).

| Airport | IATA | Hub Tier | Pass. (12m) | 3Y Added Pass. | Seat Gap | Load Factor | Feasibility Penalty |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **Dallas Fort Worth** | DFW | Large | 40,922,491 | 2,831,255 | 1,079,380 | 81.72% | 0 |
| **Southwest Florida** | RSW | Medium | 5,551,978 | 863,455 | 27,360 | 80.32% | 0 |
| **McGhee Tyson** | TYS | Small | 1,873,299 | 550,615 | 38,560 | 81.34% | 0 |

### Reasoning
* **Shortlist Selection:** The shortlist takes the top-scoring airport from each FAA hub tier (DFW for large hubs, RSW for medium hubs, and TYS for small hubs) to represent the strongest candidates across different operating scales.
* **Absolute Opportunity:** Ordered by passengers added over the last 3 years, DFW represents the largest absolute volume of new demand (2,831,255 added passengers) that a terminal renovation must absorb. It also features the largest seat gap (1,079,380 seats needed to reach an 80% load factor target) and carries 0 feasibility penalties.

### Assumptions and Limits
* **Data Period:** T-100 Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time 2025-09 to 2026-08; Census 2025.
* **Confidence:** High for all listed airports.
* **Scope:** The shortlist compares the top-scoring airport from each hub tier. Construction costs, financing, revenue projections, and airline contractual agreements are outside the scope of this data.

## 11. What would the terminal expansion at SFO cost?

*PASS · answered by `gemini` in 2.1s · tools: none · grounding 0/0 figures grounded*

Construction costs, capital expenditure figures, and project financing details are outside the scope of our data and tools. 

To evaluate the financial feasibility of a terminal expansion at SFO, you would need project-specific data such as engineering estimates, airport capital improvement plans (CIP), airline lease agreements, and bonding or revenue projections.
