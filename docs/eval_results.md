# Eval run: model `gemini`

**11/11 passed; 254/254 figures grounded in tool output.**

Checks per question: expected **tools** called; **content** regexes matched; **grounding** = every figure in the answer matches a tool value from the conversation (`agent/grounding.py`); **pick** = a cross-tier answer names the airport the tool picked.

## 1. Which airports in New England are strong candidates for terminal expansion?

*PASS · answered by `gemini` in 38.9s · tools: rank_airports, rank_airports · grounding 56/56 figures grounded*

> Corrected 3 figure(s) that matched no tool result.

Portland International Jetport (PWM) and Rhode Island T. F. Green International Airport (PVD) lead the small hub tier in New England, while Boston Logan (BOS) and Bradley International (BDL) lead the large and medium tiers.

### New England Airfield Candidates by Hub Tier

| IATA | Airport Name | City, State | Tier | Tier Rank | Score | 12M Pax | 3Y Added Pax | Load Factor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PWM** | Portland International Jetport | Portland, ME | Small | 9 of 81 | 67.7 | 1,280,974 | +208,956 | 81.67% |
| **PVD** | Rhode Island T. F. Green Int'l | Providence, RI | Small | 12 of 81 | 66.7 | 2,052,778 | +378,509 | 78.13% |
| **HVN** | Tweed New Haven Airport | New Haven, CT | Small | 39 of 81 | 52.6 | 726,028 | +251,683 | 77.79% |
| **BTV** | Patrick Leahy Burlington Int'l | Burlington, VT | Small | 47 of 81 | 49.5 | 697,750 | +57,034 | 80.93% |
| **MHT** | Manchester-Boston Regional | Manchester, NH | Small | 73 of 81 | 28.1 | 657,243 | +4,176 | 75.07% |
| **BDL** | Bradley International Airport | Hartford, CT | Medium | 17 of 36 | 53.4 | 3,188,819 | +92,456 | 81.52% |
| **BOS** | Boston Logan International | Boston, MA | Large | 10 of 30 | 55.5 | 20,984,982 | +1,510,034 | 81.00% |

*Note: Investment Opportunity Scores are relative to hub-size peers and can only be compared within the same hub tier.*

### Reasoning
- **Small Hubs (PWM & PVD):** PWM scores highest among New England small hubs (67.7) driven by strong passenger demand growth and solid capacity utilization (85.2nd percentile vs. peers). PVD follows closely (66.7) with 2,052,778 passengers and +378,509 added passengers over three years in the small-hub tier. HVN shows rapid percentage growth (15.2% CAGR) but operates on a single runway.
- **Medium Hub (BDL):** Bradley International leads the medium tier in the region (53.4) with high capacity utilization (97.2nd percentile vs. peers) and a solid 81.52% load factor.
- **Large Hub (BOS):** Boston Logan ranks 10 of 30 US large hubs (55.5) with 20,984,982 passengers and 1,510,034 added passengers over three years. [Background knowledge: Boston Logan is bounded by Boston Harbor with limited land for new airfield capacity, resulting in a 5-point feasibility penalty.]

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time performance covers Sep 2025 to Aug 2026; population data from Census 2025.
- **Confidence:** High confidence for all major airports; medium for HVN.
- **Caveats:** Scores are normalized against peer groups of the same FAA hub size. Nonhub airports in New England (under 0.05% of US passengers) are excluded unless explicitly requested.

## 2. Why does Boston lead the large hubs, and how does Bradley compare?

*PASS · answered by `gemini` in 16.2s · tools: compare_airports · grounding 33/33 figures grounded*

Boston Logan (BOS) does not lead all US large hubs overall; it ranks 10 of 30 US large hubs, but it is the only large hub in New England. Bradley International (BDL) sits in a different tier as a medium hub (ranking 17 of 36 US medium hubs) and its score cannot be directly compared to BOS.

### Side-by-Side Comparison

| Metric | Boston Logan (BOS) | Bradley International (BDL) |
| :--- | :--- | :--- |
| **FAA Hub Tier** | Large | Medium |
| **US Rank in Tier** | 10 of 30 US large hubs | 17 of 36 US medium hubs |
| **Investment Score** | 55.5 | 53.4 |
| **12M Passengers** | 20,984,982 | 3,188,819 |
| **3Y Added Passengers** | +1,510,034 | +92,456 |
| **Load Factor** | 81.00% | 81.52% |
| **Capacity Utilization** | 70th percentile vs. peers | 97.2nd percentile vs. peers |
| **Demand Growth** | 73.3rd percentile vs. peers | 38.9th percentile vs. peers |
| **Average Taxi Out** | 21.6 minutes | 16.1 minutes |
| **Delay Rate (15+ min)** | 23.47% | 18.98% |
| **Feasibility Penalty** | 5 (Site bounded by Boston Harbor) | 0 |

### Reasoning
- **Boston Logan (BOS):** Drives its score through strong absolute scale (20,984,982 passengers) and robust demand growth (+1,510,034 added passengers, ranking in the 73.3rd percentile vs. large-hub peers). However, it incurs a 5-point feasibility penalty because it is bounded by Boston Harbor with limited land for new airfield capacity.
- **Bradley International (BDL):** Operates at higher capacity utilization relative to its medium-hub peers (97.2nd percentile) with a slightly higher load factor (81.52%), but exhibits lower passenger demand growth (38.9th percentile vs. peers) and smaller absolute scale (3,188,819 passengers). BDL faces no feasibility penalty.

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time performance covers Sep 2025 to Aug 2026; population data from Census 2025.
- **Confidence:** High confidence for both airports.
- **Caveats:** Scores are relative to hub-size peers and are not comparable across different tiers.

## 3. Re-rank them with growth weighted much more heavily.

*PASS · answered by `gemini` in 19.4s · tools: rank_airports · grounding 46/46 figures grounded*

When passenger demand growth is heavily weighted (60% weight on demand growth, 10% on all other factors), Providence (PVD) and Tweed New Haven (HVN) rise in the small hub tier due to their high growth percentiles (85.2nd and 93.2nd percentiles vs. peers, respectively).

### New England Airfield Candidates (Growth-Heavy Weights)

| IATA | Airport Name | City, State | Tier | Tier Rank | Score | 3Y Passenger CAGR | Demand Growth Percentile vs. Peers |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PVD** | Rhode Island T. F. Green Int'l | Providence, RI | Small | 8 of 81 | 75.5 | 7.03% | 85.2nd |
| **HVN** | Tweed New Haven Airport | New Haven, CT | Small | 14 of 81 | 70.8 | 15.24% | 93.2nd |
| **PWM** | Portland International Jetport | Portland, ME | Small | 19 of 81 | 68.5 | 6.12% | 70.4th |
| **BTV** | Patrick Leahy Burlington Int'l | Burlington, VT | Small | 55 of 81 | 39.5 | 2.88% | 32.7th |
| **MHT** | Manchester-Boston Regional | Manchester, NH | Small | 75 of 81 | 20.5 | 0.21% | 12.3rd |
| **BDL** | Bradley International Airport | Hartford, CT | Medium | 22 of 36 | 46.3 | 0.99% | 38.9th |
| **BOS** | Boston Logan International | Boston, MA | Large | 11 of 30 | 61.0 | 2.52% | 73.3rd |

*Note: Scores are relative to hub-size peers and can only be compared within the same hub tier.*

### Reasoning
- **Small Hubs:** PVD jumps to the top of the small hub tier in New England under growth-heavy weighting, driven by robust demand growth (+378,509 added passengers). HVN also climbs significantly thanks to a 15.24% compound annual growth rate in passengers over 3 years.
- **Medium & Large Hubs:** BDL drops in its tier ranking (to 22 of 36 US medium hubs) because its 3-year passenger CAGR is relatively low (0.99%). BOS maintains a high score (61.0) and ranks 11 of 30 US large hubs due to its solid 73.3rd percentile demand growth rank among large-hub peers, despite its 5-point feasibility penalty.

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026 (growth vs Sep 2022 – Aug 2023); on-time performance covers Sep 2025 to Aug 2026; population data from Census 2025.
- **Weights:** Capacity utilization 10%, catchment growth 10%, congestion 10%, demand growth 60%, scale 10%.
- **Confidence:** High confidence for all major airports; medium for HVN.
- **Caveats:** Scores are normalized against peer groups of the same FAA hub size and must not be compared across tiers.

## 4. Compare LA and Santa Ana airport congestion levels.

*PASS · answered by `gemini` in 40.8s · tools: find_airports, find_airports, compare_airports · grounding 18/18 figures grounded*

Los Angeles International (LAX) experiences higher raw taxi-out times and delay rates than Santa Ana (SNA), though each airport's congestion is evaluated relative to its own hub-size peers.

### Congestion Comparison

| Metric | Los Angeles International (LAX) | John Wayne Orange County (SNA) |
| :--- | :--- | :--- |
| **FAA Hub Tier** | Large | Medium |
| **Congestion Percentile vs. Peers** | 37.5th percentile | 59.7th percentile |
| **Average Taxi Out** | 18.2 minutes | 16.1 minutes |
| **Delay Rate (15+ min)** | 20.41% | 20.35% |
| **National Airspace (NAS) Cancellation Rate** | 0.13% | 0.19% |
| **Operations per Runway** | 133,410 | 51,447 |

### Reasoning
- **Raw Congestion:** LAX shows heavier raw operational strain with an average taxi-out time of 18.2 minutes and 133,410 operations per runway, compared to 16.1 minutes and 51,447 operations per runway at SNA. Delay rates are nearly identical at roughly 20.4%.
- **Peer-Relative Congestion:** Because congestion scoring compares each airport to its respective peer group, SNA ranks at the 59.7th percentile for congestion among medium hubs, whereas LAX ranks at the 37.5th percentile among large hubs. 
- [Background knowledge: SNA operates under a strict nighttime curfew and a court-settled cap on annual passengers, which heavily restricts flight capacity and adds a 15-point feasibility penalty.]

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026; on-time performance covers Sep 2025 to Aug 2026.
- **Confidence:** High confidence for both airports.
- **Caveats:** Congestion percentiles are evaluated strictly against same-tier peers (large hubs for LAX, medium hubs for SNA).

## 5. What is the percentage of long haul flights out of Anchorage airport?

*PASS · answered by `gemini` in 27.7s · tools: find_airports, long_haul_share · grounding 4/4 figures grounded*

At Ted Stevens Anchorage International Airport (ANC), the long-haul share (flights of 3,000+ miles) varies by flight type:
- **Passenger flights only:** 2.71% of departing passenger flight segments are long-haul.
- **All flights (including cargo):** 29.20% of all departing flight segments are long-haul.
- **Passenger share:** 5.90% of departing passengers fly on long-haul routes.

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026.
- **Definition:** Long-haul is defined as flight segments of 3,000+ miles.
- **Confidence:** High confidence.

## 6. What about passenger flights only?

*PASS · answered by `gemini` in 8.2s · tools: none · grounding 3/3 figures grounded*

For passenger flights only, the long-haul share (3,000+ miles) at Ted Stevens Anchorage International Airport (ANC) is **2.71%** of departing passenger flight segments, carrying **5.90%** of departing passengers.

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026.
- **Definition:** Long-haul is defined as flight segments of 3,000+ miles.
- **Confidence:** High confidence.

## 7. What is the unmet flight demand in SFO airport and why?

*PASS · answered by `gemini` in 13.0s · tools: find_airports, unmet_demand · grounding 35/35 figures grounded*

San Francisco International Airport (SFO) shows moderate signals of unmet demand, requiring an estimated 662,487 additional seats over 12 months to bring its overall load factor down to a target 80.0%.

### Unmet Demand Indicators

| Metric | SFO Value | Context vs. Peers |
| :--- | :--- | :--- |
| **Overall Load Factor** | 81.64% | 80th percentile vs. large-hub peers |
| **Estimated Seat Gap** | 662,487 seats | Seats needed to reach 80.0% load factor |
| **Delay Rate (15+ min)** | 25.06% | Share of departures delayed |
| **Average Taxi Out** | 23.05 minutes | Gate-to-takeoff taxi time |
| **Operations per Runway** | 95,381.5 | Annual takeoffs/landings per open runway |
| **Congestion Percentile** | 61.67th percentile | Relative to large-hub peers |

### Fullest Routes
SFO's highest load-factor routes include:
1. **Doha (DOH):** 92.49% load factor (65,990 passengers / 71,350 seats)
2. **Newark (EWR):** 90.25% load factor (873,506 passengers / 967,878 seats)
3. **Fort Lauderdale (FLL):** 89.15% load factor (181,709 passengers / 203,828 seats)
4. **Miami (MIA):** 89.11% load factor (274,606 passengers / 308,159 seats)
5. **New York (JFK):** 89.02% load factor (956,478 passengers / 1,074,480 seats)

### Why
- **High Load Factors:** SFO's 81.64% overall load factor places it in the 80th percentile among large-hub peers, driven by tightly packed transcontinental and international trunk routes (such as EWR at 90.25% and DOH at 92.49%).
- **Operational Constraints:** SFO experiences elevated delays, with a 25.06% delay rate and an average taxi-out time of 23.1 minutes. [Background knowledge: SFO's closely spaced parallel runways often cause capacity constraints during low-visibility weather common to the Bay Area, contributing to arrival and departure delays.]

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026; on-time performance covers Sep 2025 to Aug 2026.
- **Seat Gap:** Calculated as the additional seats needed to achieve an 80.0% load factor; this is an order-of-magnitude indicator rather than a traffic forecast.
- **Confidence:** High confidence.

## 8. How do you calculate the investment score?

*PASS · answered by `gemini` in 2.7s · tools: explain_methodology · grounding 12/12 figures grounded*

The Investment Opportunity Score is calculated on a 0–100 scale to identify airports where renovations adding capacity are most likely to be profitable—specifically, airports with strong, growing demand pressing against capacity constraints.

### The Scoring Formula
1. **Peer-Relative Percentiles:** Each airport is evaluated against its FAA hub-size tier (large, medium, small, or nonhub) across five Key Performance Indicators (KPIs). Using percentiles (0–100) ensures large and small airports are judged fairly within their peer group.
2. **Weighted Sum:** The five KPIs are multiplied by their respective weights and summed. The standard weights are:
   - **Demand Growth (25%):** Mean of 3-year passenger compound annual growth rate (CAGR) and absolute passengers added.
   - **Congestion (25%):** Mean percentile of average taxi-out times, delay rates (15+ min), airspace/airport (NAS) cancellation rates, and operations per runway.
   - **Capacity Utilization (20%):** Load factor (passengers divided by seats).
   - **Scale (15%):** Log10 of annual departing passengers.
   - **Catchment Growth (15%):** Population change within 60 miles since 2020.
3. **Feasibility Penalties:** The weighted sum is reduced by any applicable feasibility penalty (ranging from 5 to 15 points) for structural constraints such as water boundaries, strict curfews, slot controls, or perimeter rules that limit capacity expansion regardless of terminal funding.

### Assumptions and Limits
- **Universe:** Scored airports include US facilities with 10,000+ scheduled departing passengers annually.
- **Out of Scope:** Construction costs, airport revenues, airline lease terms, and gate counts are outside the model's scope.
- **Confidence:** High confidence requires all KPIs present and 10+ months of on-time data.

## 9. Should we put the money into Boston or Bradley?

*PASS · answered by `gemini` in 10.9s · tools: shortlist_across_tiers · grounding 9/9 figures grounded*

If funding only one airport between Boston Logan (BOS) and Bradley International (BDL), **Boston Logan (BOS)** is the pick.

### Shortlist Comparison Across Tiers

| IATA | Airport Name | Hub Tier | 12M Passengers | 3Y Added Passengers | Seat Gap | Pick by Measure |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **BOS** | Boston Logan International | Large | 20,984,982 | +1,510,034 | 323,766 | BOS (all measures) |
| **BDL** | Bradley International Airport | Medium | 3,188,819 | +92,456 | 74,202 | — |

*Note: Because scores are relative to hub-size peers, they cannot be compared directly across tiers. This cross-tier shortlist orders the airports by absolute passenger growth.*

### Reasoning
- **Absolute Opportunity:** BOS adds significantly more volume (+1,510,034 passengers over 3 years) compared to BDL (+92,456 passengers), presenting a larger absolute demand that a terminal renovation must absorb.
- **Robustness:** The pick remains **BOS** under every absolute measure tested (3-year added passengers, annual passengers, and seat gap).
- **Feasibility Caveat:** BOS carries a 5-point penalty because it is bounded by Boston Harbor, leaving little land for airfield capacity expansion. However, terminal modernization (the focus of this investment scope) remains highly viable given the massive passenger volume.

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026; population data from Census 2025.
- **Scope:** This selection is strictly between BOS and BDL, not across all US airports. Construction costs, airport revenues, and airline lease agreements are outside scope.

## 10. If we can fund only one airport renovation in the US, which should it be?

*PASS · answered by `gemini` in 7.5s · tools: shortlist_across_tiers · grounding 38/38 figures grounded*

If funding only one airport renovation in the US, **Chicago O'Hare International Airport (ORD)** is the pick when ordered by passengers added over the last 3 years.

### National Shortlist Across Tiers

| IATA | Airport Name | Hub Tier | Tier Rank | 12M Passengers | 3Y Added Passengers | Seat Gap | Pick by Measure |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ORD** | Chicago O'Hare Int'l | Large | 2 of 30 | 42,441,190 | +7,050,294 | 0 | ORD (added pax, pax 12m) |
| **DFW** | Dallas Fort Worth Int'l | Large | 1 of 30 | 40,922,491 | +2,831,255 | 1,079,380 | DFW (seat gap) |
| **RDU** | Raleigh-Durham Int'l | Medium | 3 of 36 | 7,857,923 | +1,075,975 | 0 | — |
| **MCO** | Orlando International | Large | 3 of 30 | 28,015,447 | +932,971 | 868,631 | — |
| **RSW** | Southwest Florida Int'l | Medium | 1 of 36 | 5,551,978 | +863,455 | 27,360 | — |
| **SJU** | Luis Munoz Marin Int'l | Medium | 2 of 36 | 6,504,035 | +747,992 | 492,879 | — |
| **TYS** | McGhee Tyson Airport | Small | 1 of 81 | 1,873,299 | +550,615 | 38,560 | — |
| **GSP** | Greenville-Spartanburg | Small | 2 of 81 | 1,564,048 | +357,260 | 0 | — |
| **XNA** | Northwest Arkansas National | Small | 1,265,597 | +338,602 | 0 | — |

*Note: Scores are relative to hub-size peers and cannot be compared across tiers. This cross-tier shortlist first collects the top tier leaders and then orders them by an absolute volume measure.*

### Reasoning
- **Absolute Growth:** ORD added 7,050,294 passengers over the past three years—the largest absolute gain among top-tier hub leaders—representing the greatest volume of new demand for a renovation to absorb.
- **Alternative Measure:** If ordered by **seat gap** (unmet demand/seats needed to reach an 80% load factor), the pick shifts to **Dallas Fort Worth (DFW)**, which has a seat gap of 1,079,380 seats alongside 2,831,255 added passengers.

### Assumptions and Limits
- **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026; population data from Census 2025.
- **Methodology:** Shortlist builds from the top 3 tier leaders per hub size and orders them by absolute measures. 248 nonhub airports (under 0.05% of US passengers) are excluded.
- **Scope:** Construction costs, airport revenues, and airline contracts are outside scope.

## 11. What would the terminal expansion at SFO cost?

*PASS · answered by `gemini` in 1.3s · tools: none · grounding 0/0 figures grounded*

I cannot answer questions about construction costs; that is outside the model's scope. 

To evaluate terminal expansion opportunities, data on passenger demand, growth trends, capacity utilization, congestion metrics, and unmet demand indicators (such as load factors and seat gaps) would be needed.
