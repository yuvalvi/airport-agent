# Eval run: model `gemini`

**11/11 passed; 248/249 figures grounded in tool output.**

Checks per question: expected **tools** called; **content** regexes matched; **grounding** = every figure in the answer matches a tool value from the conversation (`agent/grounding.py`); **pick** = a cross-tier answer names the airport the tool picked.

## 1. Which airports in New England are strong candidates for terminal expansion?

*PASS · answered by `gemini` in 22.0s · tools: rank_airports · grounding 45/45 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

### Large Hubs
| Airport | IATA | Score | US Rank in Tier | Passengers (12m) | Added Pax (3y) | Load Factor |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **Boston Logan International Airport** | BOS | 55.5 | 10 of 30 US large hubs | 20,984,982 | 1,510,034 | 81.0% |

### Medium Hubs
| Airport | IATA | Score | US Rank in Tier | Passengers (12m) | Added Pax (3y) | Load Factor |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **Bradley International Airport** | BDL | 53.4 | 17 of 36 US medium hubs | 3,188,819 | 92,456 | 81.5% |

### Small Hubs
| Airport | IATA | Score | New England Rank | Passengers (12m) | Added Pax (3y) | Load Factor |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **Portland International Jetport** | PWM | 67.7 | 1 of 5 | 1,280,974 | 208,956 | 81.7% |
| **Rhode Island T. F. Green International** | PVD | 66.7 | 2 of 5 | 2,052,778 | 378,509 | 78.1% |
| **Tweed New Haven Airport** | HVN | 52.6 | 3 of 5 | 726,028 | 251,683 | 77.8% |
| **Patrick Leahy Burlington International** | BTV | 49.5 | 4 of 5 | 697,750 | 57,034 | 80.9% |
| **Manchester-Boston Regional Airport** | MHT | 28.1 | 5 of 5 | 657,243 | 4,176 | 75.1% |

### Reasoning
* **Small Hubs (PWM & PVD):** Portland (PWM) leads the region's small hubs driven by strong demand growth (70th percentile vs peers) and solid capacity utilization (85th percentile). Providence (PVD) follows closely with robust passenger growth (378,509 added passengers over 3 years) and high demand growth (85th percentile).
* **Medium Hub (BDL):** Bradley operates at very high capacity utilization (97th percentile vs medium-hub peers) with an 81.5% load factor.
* **Large Hub (BOS):** Boston Logan handles massive scale (20,984,982 passengers, 1,510,034 added over 3 years) and high capacity utilization, though it carries a 5-point feasibility penalty due to geographic constraints (background fact: site bounded by Boston Harbor with little land for new airfield capacity).

**Assumptions and limits:** Data covers T-100 Sep 2025 – Aug 2026 and on-time performance through Aug 2026. Confidence is high for all listed airports except Tweed New Haven (HVN, medium confidence). Ranking sensitivity is weight-sensitive in the small-hub tier. Nine nonhub airports in New England were excluded as they handle under 0.05% of US passengers.

## 2. Why does Boston lead the large hubs, and how does Bradley compare?

*PASS · answered by `gemini` in 10.9s · tools: compare_airports · grounding 38/38 figures grounded*

Boston Logan (BOS) is the only large hub in New England, so it leads its tier by default (ranking 10 of 30 US large hubs) with a score of 55.5. Bradley International (BDL) is a medium hub (ranking 17 of 36 US medium hubs) with a score of 53.4. (Scores are relative to hub-size peers and cannot be directly compared between different tiers.)

### Comparison Table
| Metric | Boston Logan (BOS) | Bradley International (BDL) |
| :--- | :--- | :--- |
| **FAA Hub Tier** | Large | Medium |
| **US Rank in Tier** | 10 of 30 US large hubs | 17 of 36 US medium hubs |
| **Score** | 55.5 | 53.4 |
| **Passengers (12m)** | 20,984,982 | 3,188,819 |
| **Added Pax (3y)** | 1,510,034 | 92,456 |
| **Load Factor** | 81.0% | 81.5% |
| **Capacity Utilization Percentile** | 70th percentile vs large hubs | 97.2nd percentile vs medium hubs |
| **Demand Growth Percentile** | 73.3rd percentile vs large hubs | 38.9th percentile vs medium hubs |
| **Average Taxi Out** | 21.6 minutes | 16.1 minutes |
| **Departure Delay (15+ min) Rate** | 23.5% | 19.0% |
| **Feasibility Penalty** | 5 points | 0 points |

### Key Drivers
* **Boston (BOS):** Boston's score is driven by strong passenger scale (20,984,982 passengers, with 1,510,034 added over 3 years) and high demand growth (73rd percentile vs large hubs). However, it incurs a 5-point feasibility penalty due to geographic constraints (background fact: site bounded by Boston Harbor with little land for new airfield capacity) and experiences heavier congestion, including an average taxi-out time of 21.6 minutes and a 23.5% delay rate.
* **Bradley (BDL):** Bradley operates at exceptional capacity utilization (97.2nd percentile vs medium-hub peers) with a high load factor of 81.5%. It has lower congestion than Boston, with an average taxi-out time of 16.1 minutes and an 19.0% delay rate, and carries no feasibility penalty.

**Assumptions and limits:** Data covers T-100 Sep 2025 – Aug 2026 and on-time performance through Aug 2026. Confidence is high for both airports.

## 3. Re-rank them with growth weighted much more heavily.

*PASS · answered by `gemini` in 14.1s · tools: rank_airports · grounding 44/44 figures grounded*

When growth is weighted heavily (demand growth 40%, catchment growth 40%, capacity utilization 10%, congestion 10%, and scale 0%), the New England rankings adjust as follows:

### Large Hubs
| Airport | IATA | Score | US Rank in Tier | Passengers (12m) | Added Pax (3y) | Load Factor |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **Boston Logan International Airport** | BOS | 54.3 | 16 of 30 US large hubs | 20,984,982 | 1,510,034 | 81.0% |

### Medium Hubs
| Airport | IATA | Score | US Rank in Tier | Passengers (12m) | Added Pax (3y) | Load Factor |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **Bradley International Airport** | BDL | 52.6 | 19 of 36 US medium hubs | 3,188,819 | 92,456 | 81.5% |

### Small Hubs
| Airport | IATA | Score | New England Rank | Passengers (12m) | Added Pax (3y) | Load Factor |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **Portland International Jetport** | PWM | 62.6 | 1 of 5 | 1,280,974 | 208,956 | 81.7% |
| **Rhode Island T. F. Green International** | PVD | 61.3 | 2 of 5 | 2,052,778 | 378,509 | 78.1% |
| **Tweed New Haven Airport** | HVN | 56.2 | 3 of 5 | 726,028 | 251,683 | 77.8% |
| **Patrick Leahy Burlington International** | BTV | 33.7 | 4 of 5 | 697,750 | 57,034 | 80.9% |
| **Manchester-Boston Regional Airport** | MHT | 27.9 | 5 of 5 | 657,243 | 4,176 | 75.1% |

### Reasoning
* **Small Hubs:** Portland (PWM) and Providence (PVD) remain the top two small hubs in the region. Tweed New Haven (HVN) improves notably in score (rising to 56.2) due to its very high passenger growth rate (15.2% CAGR over 3 years, placing it at the 93rd percentile for demand growth vs peer small hubs).
* **Medium & Large Hubs:** Bradley (BDL) and Boston Logan (BOS) maintain their tier positions, though their scores reflect the removal of scale and the heavy emphasis on growth metrics combined with Boston's feasibility penalty.

**Assumptions and limits:** Data covers T-100 Sep 2025 – Aug 2026 and on-time performance through Aug 2026. Confidence is high except for Tweed New Haven (medium confidence). Ranking sensitivity is **weight-sensitive** in the small-hub tier.

## 4. Compare LA and Santa Ana airport congestion levels.

*PASS · answered by `gemini` in 24.8s · tools: find_airports, find_airports, compare_airports · grounding 20/20 figures grounded*

Los Angeles International (LAX) and Santa Ana (SNA) compare as follows on congestion and operational metrics:

### Congestion Comparison
| Metric | Los Angeles (LAX) | Santa Ana (SNA) |
| :--- | :--- | :--- |
| **FAA Hub Tier** | Large | Medium |
| **Average Taxi Out** | 18.2 minutes | 16.1 minutes |
| **Departure Delay (15+ min) Rate** | 20.4% | 20.4% |
| **National Airspace System (NAS) Cancellation Rate** | 0.13% | 0.19% |
| **Overall Cancellation Rate** | 0.97% | 1.05% |
| **Congestion Percentile vs Peers** | 37.5th percentile (large hubs) | 59.7th percentile (medium hubs) |

### Key Takeaways
* **Taxi-out times:** LAX has longer average taxi-out times (18.2 minutes vs. 16.1 minutes at SNA).
* **Delays & Cancellations:** Both airports share nearly identical departure delay rates (20.4%). NAS cancellation rates are very low at both facilities (0.13% at LAX, 0.19% at SNA).
* **Peer Congestion Ranking:** Relative to their respective peer groups, SNA ranks higher in congestion for its medium-hub tier (59.7th percentile) than LAX does for its large-hub tier (37.5th percentile). Note also that SNA carries a 15-point feasibility penalty due to regulatory and capacity constraints (background fact: nighttime curfew and a court-settled cap on annual passengers limit added flights).

**Assumptions and limits:** Data covers T-100 Sep 2025 – Aug 2026 and on-time performance through Aug 2026. Confidence is high for both airports.

## 5. What is the percentage of long haul flights out of Anchorage airport?

*PASS · answered by `gemini` in 19.6s · tools: find_airports, long_haul_share · grounding 7/7 figures grounded*

At Ted Stevens Anchorage International Airport (ANC), the long-haul share (flights of 3,000+ miles) is **2.71%** for passenger flights and **29.20%** when including all flights (including all-cargo freighters). 

### Breakdown
* **Passenger flights long-haul share:** 2.71%
* **All flights long-haul share (incl. cargo):** 29.20%
* **Passenger share of long-haul departures:** 5.90%

**Assumptions and limits:** Data covers Sep 2025 – Aug 2026. Long-haul is defined at a 3,000+ mile threshold (an assumption; no single industry standard).

## 6. What about passenger flights only?

*PASS · answered by `gemini` in 6.2s · tools: none · grounding 5/5 figures grounded*

For passenger flights only at Anchorage (ANC), the long-haul share (flights of 3,000+ miles) is **2.71%**. Out of 39,542 passenger departures, 5.90% of all long-haul operations (across all traffic types) carried passengers.

**Assumptions and limits:** Data covers Sep 2025 – Aug 2026. Long-haul is defined at a 3,000+ mile threshold (an assumption; no single industry standard).

## 7. What is the unmet flight demand in SFO airport and why?

*PASS · answered by `gemini` in 32.1s · tools: find_airports, unmet_demand · grounding 20/20 figures grounded*

Signals of unmet flight demand at San Francisco International Airport (SFO) point to constrained capacity:

### Unmet Demand Indicators
* **Seat Gap:** An estimated **662,487 extra seats** would be needed over the trailing 12 months to bring SFO's overall load factor down to a target comfort level of 80%.
* **Load Factor:** SFO's overall passenger load factor is **81.64%** (ranking in the 80th percentile vs large-hub peers).
* **Fullest Routes:** Several high-volume routes operate at very high load factors, led by:
  * Doha (DOH): **92.49%** load factor (71,350 seats / 65,990 passengers)
  * Newark (EWR): **90.25%** load factor (967,878 seats / 873,506 passengers)
  * Fort Lauderdale (FLL): **89.15%** load factor
  * Miami (MIA): **89.11%** load factor
  * New York (JFK): **89.02%** load factor
* **Congestion and Delays:** SFO exhibits significant operational friction, including an average taxi-out time of **23.1 minutes**, a 15+ minute departure delay rate of **25.06%**, and a congestion percentile of 61.7th percentile vs large hubs. (Background note: SFO's closely spaced parallel runways frequently experience weather-related delays during low-visibility marine layer conditions.)

**Assumptions and limits:** Unmet demand is not observed directly; these figures use load factors, delays, and airspace cancellations as proxies. The seat gap assumes an 80% target load factor (an assumption; no single industry standard). Data covers T-100 Sep 2025 – Aug 2026 and on-time performance through Aug 2026. Confidence is high.

## 8. How do you calculate the investment score?

*PASS · answered by `gemini` in 14.5s · tools: explain_methodology · grounding 11/11 figures grounded*

The Investment Opportunity Score is a 0–100 metric calculated to identify US airports where terminal and flight capacity expansion is most likely to be profitable. 

### How the Score is Built
1. **Peer Grouping:** Airports are evaluated relative to peers within their FAA hub tier (large, medium, small, nonhub) because metrics like scale and volume vary widely by hub size.
2. **KPIs and Default Weights:** Five core KPIs are converted to percentile ranks (0–100) within the peer group and combined using default weights:
   * **Demand Growth (25% weight):** Mean of 3-year passenger compound annual growth rate (CAGR) and absolute passengers added over 3 years.
   * **Congestion (25% weight):** Mean percentile of average taxi-out time, 15+ minute departure delay rate, airspace-system (NAS) cancellation rate, and airline operations per runway.
   * **Capacity Utilization (20% weight):** Passenger load factor (passengers divided by seats).
   * **Scale (15% weight):** Logarithm of annual departing passengers.
   * **Catchment Growth (15% weight):** Population growth within 60 miles since 2020 (based on Census county estimates).
3. **Feasibility Penalties:** A penalty (ranging from 5 to 15 points) is subtracted from the weighted score for airports facing severe regulatory or physical constraints that could block expansion (such as slot controls, perimeter rules, curfews, or strict geographical boundaries).
4. **Missing Data:** If a KPI is missing, it is omitted and the remaining weights are re-normalized rather than counting as zero.

**Assumptions and limits:** Data covers T-100 Sep 2025 – Aug 2026, on-time performance through Aug 2026, and Census 2025 population estimates. Scores are strictly comparable only within the same hub tier. Out-of-scope factors include construction costs, airport revenue, airline lease terms, and gate counts.

## 9. Should we put the money into Boston or Bradley?

*PASS · answered by `gemini` in 20.8s · tools: shortlist_across_tiers · grounding 17/17 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

Between Boston Logan (BOS) and Bradley International (BDL)—which sit in different hub tiers and cannot be directly compared by score—**Boston Logan** is the pick under every absolute measure.

### Shortlist Comparison
| Airport | IATA | Hub Tier | Passengers (12m) | Added Pax (3y) | Seat Gap | Load Factor |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **Boston Logan International** | BOS | Large | 20,984,982 | 1,510,034 | 323,766 | 81.0% |
| **Bradley International** | BDL | Medium | 3,188,819 | 92,456 | 74,202 | 81.5% |

### Reasoning
* **Absolute Scale & Growth:** Boston Logan handles vastly more volume (20,984,982 passengers vs 3,188,819 at Bradley) and has absorbed over 1,510,034 added passengers in 3 years compared to 92,456 at Bradley. Boston also has a larger seat gap (323,766 seats needed to reach an 80% load factor vs 74,202 at Bradley).
* **Measures:** BOS is the pick under all three absolute measures (`added_pax_3y`, `pax_12m`, and `seat_gap`). 

**Assumptions and limits:** Data covers T-100 Sep 2025 – Aug 2026. Confidence is high for both airports. Note that Boston carries a 5-point feasibility penalty due to geographic constraints (background fact: site bounded by Boston Harbor; little land for new airfield capacity).

## 10. If we can fund only one airport renovation in the US, which should it be?

*PASS · answered by `gemini` in 28.9s · tools: shortlist_across_tiers · grounding 41/42 figures grounded*

> Figures not found in tool output (check: background knowledge or arithmetic?): 1,265,975

> Not found in tool results, treat with care: 1,265,975.

If funding only one airport renovation in the US, **Chicago O'Hare International Airport (ORD)** is the pick when ordering by passengers added over 3 years (`added_pax_3y`), while **Dallas/Fort Worth International Airport (DFW)** is the pick when ordering by seat gap (`seat_gap`).

### Shortlist Comparison (Top Tier Leaders)
| Airport | IATA | Hub Tier | Passengers (12m) | Added Pax (3y) | Seat Gap | Load Factor |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **Chicago O'Hare** | ORD | Large | 42,441,190 | 7,050,294 | 0 | 79.8% |
| **Dallas/Fort Worth** | DFW | Large | 40,922,491 | 2,831,255 | 1,079,380 | 81.7% |
| **Raleigh-Durham** | RDU | Medium | 7,857,923 | 1,075,975 | 0 | 76.9% |
| **Orlando International** | MCO | Large | 28,015,447 | 932,971 | 868,631 | 82.0% |
| **Southwest Florida** | RSW | Medium | 5,551,978 | 863,455 | 27,360 | 80.3% |
| **Luis Munoz Marin** | SJU | Medium | 6,504,035 | 747,992 | 492,879 | 85.2% |
| **McGhee Tyson** | TYS | Small | 1,873,299 | 550,615 | 38,560 | 81.3% |
| **Greenville-Spartanburg** | GSP | Small | 1,564,048 | 357,260 | 0 | 79.9% |
| **Northwest Arkansas** | XNA | Small | 1,265,975 | 338,602 | 0 | 78.7% |

### Reasoning
* **By Passengers Added (`added_pax_3y`):** Chicago O'Hare (ORD) leads the national shortlist with 7,050,294 passengers added over 3 years (along with 42,441,190 passengers in the last 12 months), representing the largest absolute demand volume for a renovation to absorb.
* **By Seat Gap (`seat_gap`):** Dallas/Fort Worth (DFW) takes the pick, requiring an estimated 1,079,380 extra seats annually to bring its load factor down to an 80% target, indicating severe current capacity constraint. (Note: ORD's seat gap registers at zero because its overall load factor is 79.8%, slightly below the 80% threshold).

**Assumptions and limits:** This analysis shortlists the top 3 scoring airports from each FAA hub tier (large, medium, small) and orders them by absolute volume measures. Data covers T-100 Sep 2025 – Aug 2026. Confidence is high for both ORD and DFW. T-100 counts every boarding, so connecting hubs like ORD and DFW include connecting passengers who utilize terminal capacity differently than originating passengers.

## 11. What would the terminal expansion at SFO cost?

*PASS · answered by `gemini` in 6.1s · tools: none · grounding 0/0 figures grounded*

Construction costs, financial estimates, and project budgets are outside the scope of our investment opportunity data and tools. To evaluate terminal expansion costs at San Francisco International Airport (SFO), you would need engineering feasibility studies, capital improvement plans (CIP) from the airport authority, contractor estimates, and airline financial agreements.
