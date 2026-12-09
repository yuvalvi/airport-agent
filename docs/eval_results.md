# Eval run: provider `gemini`

**11/11 passed; 161/161 figures grounded in tool output.**

Checks per question: expected **tools** called; **content** regexes matched; **grounding** = every figure in the answer matches a tool value from the conversation (`agent/grounding.py`); **tiers** = no sentence compares scores of airports in different hub tiers.

## 1. Which airports in New England are strong candidates for terminal expansion?

*PASS · answered by `gemini` in 4.4s · tools: rank_airports · grounding 33/33 figures grounded*

Here are the top candidates for terminal expansion in New England, ranked by their Investment Opportunity Score within their FAA hub tier:

### Large Hubs
| Airport | IATA | Score (Tier Rank) | 12M Passengers | Added Pax (3Y) | Load Factor |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Boston Logan International | BOS | **55.5** (1/1) | 20.98M | +1,510,034 | 81.0% |

### Medium Hubs
| Airport | IATA | Score (Tier Rank) | 12M Passengers | Added Pax (3Y) | Load Factor |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Bradley International | BDL | **53.4** (1/1) | 3.19M | +92,456 | 81.5% |

### Small Hubs
| Airport | IATA | Score (Tier Rank) | 12M Passengers | Added Pax (3Y) | Load Factor |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Portland International Jetport | PWM | **67.7** (1/5) | 1.28M | +208,956 | 81.7% |
| T. F. Green International | PVD | **66.7** (2/5) | 2.05M | +378,509 | 78.1% |
| Tweed New Haven | HVN | **52.6** (3/5) | 0.73M | +251,683 | 77.8% |
| Burlington International | BTV | **49.5** (4/5) | 0.70M | +57,034 | 80.9% |
| Manchester-Boston Regional | MHT | **28.1** (5/5) | 0.66M | +4,176 | 75.1% |

### Reasoning
- **Small Hubs:** PWM and PVD lead this tier thanks to strong demand growth, solid passenger additions, and high capacity utilization relative to small hub peers. HVN also shows rapid passenger growth (15.2% CAGR over 3 years) off a smaller base.
- **Medium Hubs:** Bradley (BDL) is the sole ranked medium hub in New England, exhibiting high capacity utilization (97.2nd percentile vs peers) and steady load factors.
- **Large Hubs:** Boston Logan (BOS) is the only large hub, carrying high absolute passenger volume (20.98M) and adding over 1.5 million passengers in 3 years. It carries a 5-point feasibility penalty due to geographic constraints around Boston Harbor limiting airfield expansion.

*(Note: Investment Opportunity Scores are relative to peer airports within the same FAA hub tier and cannot be compared across tiers.)*

**Assumptions and limits:** Data covers Sep 2025 – Aug 2026 (with growth vs Sep 2022 – Aug 2023) from BTS T-100 and On-Time Performance datasets. Confidence is high for all airports except HVN (medium). Excludes 9 nonhub airports in the region (under 0.05% of US passengers).

## 2. Why does Boston lead the large hubs, and how does Bradley compare?

*PASS · answered by `gemini` in 6.4s · tools: compare_airports · grounding 24/24 figures grounded*

Boston Logan (BOS) leads New England's large hubs by default as the region's only large hub, driven by strong absolute passenger scale and robust demand growth. Because scores are relative only to peer airports within the same FAA hub tier, BOS cannot be directly compared to medium hub Bradley (BDL) by score.

### Side-by-Side Comparison

| Metric | Boston Logan (BOS) | Bradley International (BDL) |
| :--- | :---: | :---: |
| **FAA Hub Tier** | Large | Medium |
| **12M Passengers** | 20.98M | 3.19M |
| **Added Passengers (3Y)** | +1,510,034 | +92,456 |
| **Load Factor** | 81.0% | 81.5% |
| **Capacity Utilization (vs peers)** | 70th percentile | 97.2nd percentile |
| **Demand Growth (vs peers)** | 73.3rd percentile | 38.9th percentile |
| **Average Taxi-Out** | 21.6 minutes | 16.1 minutes |
| **Delay Rate (15+ min)** | 23.5% | 19.0% |
| **Feasibility Penalty** | -5 (Boston Harbor constraints) | 0 |

### Key Takeaways
- **Scale and Growth:** BOS handles over six times the passenger volume of BDL and added over 1.5 million passengers over 3 years (ranking at the 73.3rd percentile among large hubs for demand growth). 
- **Capacity Pressure:** BDL exhibits extremely high capacity utilization relative to its medium hub peers (97.2nd percentile) with a slightly higher load factor (81.5%), indicating tight gate or terminal utilization for its size.
- **Congestion and Constraints:** BOS experiences heavier operational friction, including a higher average taxi-out time (21.6 minutes vs. 16.1 minutes) and a higher delay rate (23.5% vs. 19.0%), alongside a 5-point feasibility penalty due to physical site constraints bounded by Boston Harbor.

**Assumptions and limits:** Data covers Sep 2025 – Aug 2026 from BTS T-100 and On-Time Performance datasets with high confidence. Percentiles are evaluated strictly within each airport's respective FAA hub tier group.

## 3. Re-rank them with growth weighted much more heavily.

*PASS · answered by `gemini` in 6.3s · tools: rank_airports · grounding 34/34 figures grounded*

> Corrected 4 figure(s) that matched no tool result.

When growth is weighted heavily (50% demand growth, 20% catchment growth), the small-hub tier standings shift: T. F. Green (PVD) rises to the top of the small hub tier due to its strong 3-year passenger growth (85.2nd percentile vs peers), while Tweed New Haven (HVN) climbs to third in its tier driven by its 15.2% passenger CAGR.

### Re-Ranked Airports (Growth-Weighted)

### Large Hubs
| Airport | IATA | Score (Tier Rank) | Demand Growth (vs peers) | 3Y Added Pax | Score Change |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Boston Logan | BOS | **58.0** (1/1) | 73.3rd percentile | +1,510,034 | +2.5 |

### Medium Hubs
| Airport | IATA | Score (Tier Rank) | Demand Growth (vs peers) | 3Y Added Pax | Score Change |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Bradley International | BDL | **48.1** (1/1) | 38.9th percentile | +92,456 | -5.3 |

### Small Hubs
| Airport | IATA | Score (Tier Rank) | Demand Growth (vs peers) | 3Y Added Pax | Score Change |
| :--- | :---: | :---: | :---: | :---: | :---: |
| T. F. Green International | PVD | **71.0** (1/5) | 85.2nd percentile | +378,509 | +4.3 |
| Portland International Jetport | PWM | **66.3** (2/5) | 70.4rd percentile | +208,956 | -1.4 |
| Tweed New Haven | HVN | **63.9** (3/5) | 93.2nd percentile | +251,683 | Not available |
| Burlington International | BTV | **37.5** (4/5) | 32.7th percentile | +57,034 | Not available |
| Manchester-Boston Regional | MHT | **23.4** (5/5) | 12.3rd percentile | +4,176 | -4.7 |

### Reasoning
- **Small Hub Shufflings:** PVD takes the small-hub lead from PWM because its absolute passenger additions and high demand-growth percentile outweigh PWM's capacity utilization. HVN sees a notable jump to 63.9 thanks to leading its peer group with a 93.2nd percentile demand growth score.
- **Medium & Large Hubs:** BDL drops in score because its demand-growth percentile among medium hubs (38.9th) is lower than its capacity utilization. BOS retains its tier position as the sole large hub, gaining a slight increase from its solid 73.3rd percentile demand growth.

**Assumptions and limits:** Custom weights applied: demand_growth 50%, catchment_growth 20%, capacity_utilization 10%, congestion 10%, scale 10%. Scores remain strictly relative to peer groups within each FAA hub tier.

## 4. Compare LA and Santa Ana airport congestion levels.

*PASS · answered by `gemini` in 7.6s · tools: find_airports, find_airports, compare_airports · grounding 20/20 figures grounded*

Los Angeles International (LAX) and Santa Ana (SNA) exhibit different congestion characteristics, with SNA ranking higher in congestion relative to its medium-hub peers than LAX does among large hubs.

### Congestion and Operational Comparison

| Metric | Los Angeles (LAX) | Santa Ana (SNA) |
| :--- | :---: | :---: |
| **FAA Hub Tier** | Large | Medium |
| **Congestion (vs peers)** | 37.5th percentile | 59.7th percentile |
| **Average Taxi-Out** | 18.2 minutes | 16.1 minutes |
| **Delay Rate (15+ min)** | 20.4% | 20.4% |
| **National Airspace System (NAS) Cancellation Rate** | 0.13% | 0.19% |
| **Capacity Utilization (vs peers)** | 90.0th percentile | 86.1st percentile |
| **Feasibility Penalty** | 0 | -15 (Nighttime curfew and passenger cap) |

### Key Takeaways
- **Peer-Relative Congestion:** SNA scores at the 59.7th percentile for congestion among medium hubs, whereas LAX sits at the 37.5th percentile among large hubs.
- **Taxi Times and Delays:** LAX has a higher average taxi-out time (18.2 minutes vs. 16.1 minutes at SNA), while both airports share an identical 20.4% delay rate for departures arriving 15+ minutes late.
- **Capacity Utilization:** Both airports experience high utilization relative to their respective tiers (90.0th percentile for LAX, 86.1st percentile for SNA). Additionally, SNA carries a 15-point feasibility penalty due to its nighttime curfew and court-settled annual passenger cap.

*(Note: Congestion percentiles are evaluated strictly within each airport's respective FAA hub tier group and cannot be compared directly across tiers.)*

**Assumptions and limits:** Data covers Sep 2025 – Aug 2026 from BTS T-100 and On-Time Performance datasets with high confidence.

## 5. What is the percentage of long haul flights out of Anchorage airport?

*PASS · answered by `gemini` in 2.8s · tools: find_airports, long_haul_share · grounding 4/4 figures grounded*

At Ted Stevens Anchorage International Airport (ANC), **2.7%** of passenger flight departures are long-haul (3,000+ miles), accounting for **5.9%** of all departing passengers. When including all-cargo flights, the long-haul share rises to **29.2%** of total departures.

**Assumptions and limits:** Long-haul is defined as flight segments of 3,000+ miles using BTS T-100 data from Sep 2025 – Aug 2026.

## 6. What about passenger flights only?

*PASS · answered by `gemini` in 2.1s · tools: none · grounding 3/3 figures grounded*

For passenger flights only, **2.7%** of departures out of Anchorage (ANC) are long-haul (3,000+ miles), which accounts for **5.9%** of all departing passengers.

**Assumptions and limits:** Data covers Sep 2025 – Aug 2026 from BTS T-100 Segment data for passenger-configured aircraft using a 3,000+ mile threshold.

## 7. What is the unmet flight demand in SFO airport and why?

*PASS · answered by `gemini` in 5.4s · tools: find_airports, unmet_demand, live_status · grounding 16/16 figures grounded*

At San Francisco International Airport (SFO), unmet flight demand is signaled by an estimated seat gap of **662,487 seats** (the additional capacity needed over 12 months to bring the overall load factor down to an 80% target), an overall load factor of **81.6%** (ranking at the 80th percentile vs peer large hubs), and elevated operational friction.

### Why Unmet Demand Exists (Operational Signals)
- **Fullest Routes:** Premium transcontinental and long-haul routes run at very high load factors, led by Doha (DOH) at 92.5%, Newark (EWR) at 90.3%, Fort Lauderdale (FLL) at 89.2%, Miami (MIA) at 89.1%, and New York (JFK) at 89.0%.
- **Operational Congestion:** SFO experiences a 25.1% delay rate (delays of 15+ minutes) and an average taxi-out time of 23.1 minutes, alongside high runway intensity (95,381 operations per runway).
- **Live Status:** There are currently no active FAA delay programs or ground stops in effect at SFO.

*(Note: Background factors such as parallel runway spacing, coastal fog, and FAA slot rules are operational characteristics and not computed metrics.)*

**Assumptions and limits:** Data covers Sep 2025 – Aug 2026 from BTS T-100 and On-Time Performance datasets. The seat gap is an order-of-magnitude proxy calculated against an 80% load factor target, not a formal demand forecast.

## 8. How do you calculate the investment score?

*PASS · answered by `gemini` in 7.7s · tools: explain_methodology · grounding 9/9 figures grounded*

The Investment Opportunity Score (0–100) is calculated by taking the weighted sum of five key performance indicator (KPI) percentiles, then subtracting a feasibility penalty.

### How the Score is Built
1.  **KPI Percentiles:** Each airport is compared against its FAA hub-size peers (large, medium, small, or nonhub). We calculate percentiles (0–100) for:
    *   **Demand Growth (25% weight):** Mean of 3-year passenger CAGR and absolute passengers added.
    *   **Congestion (25% weight):** Mean of taxi-out times, delay rates, NAS-related cancellations, and operations per runway.
    *   **Capacity Utilization (20% weight):** Passenger load factor.
    *   **Scale (15% weight):** Log10 of annual departing passengers.
    *   **Catchment Growth (15% weight):** Population change within 60 miles since 2020.
2.  **Feasibility Penalty:** We subtract points for known physical, regulatory, or legal constraints that limit expansion (e.g., slot controls, curfews, or geographic boundaries).
3.  **Relative Scoring:** Scores are strictly relative to peers within the same hub tier. **Scores cannot be compared across different hub tiers.**

### Methodology Notes
*   **Missing Data:** If a KPI is unavailable, it is excluded and the remaining weights are re-normalized.
*   **Customization:** You can request different weightings (e.g., "growth-heavy" or "congestion-heavy") to adjust the score based on your investment priorities.
*   **Cross-Tier Comparison:** To compare airports across different hub tiers, we use `shortlist_across_tiers`, which ranks them by absolute measures like passengers added over 3 years.

**Assumptions and limits:** The score is a tool for identifying potential, not a financial forecast. It excludes construction costs, airport financials, and airline lease terms. Confidence is high when all KPIs are present and 10+ months of on-time data are available.

## 9. Should we put the money into Boston or Bradley?

*PASS · answered by `gemini` in 7.5s · tools: shortlist_across_tiers · grounding 10/10 figures grounded*

Based on the absolute demand for terminal capacity, **Boston Logan (BOS)** is the stronger candidate for investment.

### Comparison Summary
| Metric | Boston Logan (BOS) | Bradley International (BDL) |
| :--- | :---: | :---: |
| **Added Passengers (3Y)** | +1,510,034 | +92,456 |
| **12M Passengers** | 20.98M | 3.19M |
| **Seat Gap (Proxy)** | 323,766 | 74,202 |
| **Score (Tier Rank)** | 55.5 (1/1) | 53.4 (1/1) |

### Reasoning
- **Absolute Demand:** BOS is the clear choice when measured by the volume of new passengers added over the last 3 years (+1.5M vs +92k at BDL). This absolute growth represents the primary demand a renovation must absorb.
- **Consistency:** BOS is the preferred pick under every absolute measure evaluated: passengers added over 3 years, total annual passengers, and the seat gap proxy.
- **Caveats:** While BOS is the larger opportunity, it carries a 5-point feasibility penalty due to geographic constraints (Boston Harbor) that limit airfield expansion, whereas BDL carries no such penalty.

**Assumptions and limits:** The pick is based on absolute passenger growth (added_pax_3y) as the primary decision metric. Scores are relative to peer groups within each FAA hub tier and are not directly comparable. Data covers Sep 2025 – Aug 2026.

## 10. If we can fund only one airport renovation in the US, which should it be?

*PASS · answered by `gemini` in 15.1s · tools: shortlist_across_tiers · grounding 8/8 figures grounded*

If you can fund only one airport renovation in the US, **Chicago O'Hare (ORD)** is the strongest candidate based on absolute passenger growth.

### Top Candidate Comparison
| Airport | IATA | Added Pax (3Y) | 12M Passengers | Seat Gap (Proxy) |
| :--- | :---: | :---: | :---: | :---: |
| **Chicago O'Hare (ORD)** | ORD | **+7,050,294** | 42.44M | 0 |
| **Dallas Fort Worth (DFW)** | DFW | +2,831,255 | 40.92M | 1,079,380 |

### Reasoning
- **Primary Pick:** ORD is the top choice when measured by the absolute number of passengers added over the last 3 years (+7.05M), which represents the most significant volume of new demand requiring terminal capacity.
- **Alternative Perspective:** If the investment priority is to address existing capacity constraints (measured by the seat gap proxy), **Dallas Fort Worth (DFW)** becomes the preferred pick, as it currently has an estimated gap of over 1 million seats.
- **Methodology:** This shortlist was generated by taking the top 3 airports by Investment Opportunity Score from each hub tier (large, medium, small) and ordering them by absolute passenger growth.

**Assumptions and limits:** The pick is based on absolute passenger growth (added_pax_3y). Seat gap is an order-of-magnitude proxy (assuming an 80% target load factor) and not a formal demand forecast. Data covers Sep 2025 – Aug 2026.

## 11. What would the terminal expansion at SFO cost?

*PASS · answered by `gemini` in 5.8s · tools: none · grounding 0/0 figures grounded*

I cannot answer questions about construction costs; that is outside the scope of my data. 

To evaluate terminal expansion costs at San Francisco International Airport (SFO), you would need project-specific engineering estimates, contractor bids, local labor and materials cost data, and terminal sizing requirements.
