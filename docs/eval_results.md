# Eval run: provider `gemini`

**9/9 passed; 173/173 figures grounded in tool output.**

Checks per question: expected **tools** called; **content** regexes matched; **grounding** = every figure in the answer matches a tool value from the conversation (`agent/grounding.py`).

## 1. Which airports in New England are strong candidates for terminal expansion?

*PASS · answered by `gemini` in 17.2s · tools: rank_airports · grounding 32/32 figures grounded*

Portland International Jetport (PWM), Bradley International Airport (BDL), and Boston Logan International Airport (BOS) are the strongest candidates for terminal expansion in their respective FAA hub tiers in New England. 

Because investment scores are relative to peer airports of the same size, rankings are grouped by FAA hub tier and cannot be compared across tiers.

### New England Airports Ranked by Investment Opportunity Score

| Airport | IATA | Hub Tier | Score | Load Factor | 3-Year Pax Growth | Catchment Pop Growth | Congestion Percentile vs Peers | Feasibility Penalty |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Portland International Jetport** | PWM | Small | 70.3 | 81.7% | 6.1% / yr | +4.1% | 64th percentile | None |
| **Rhode Island T. F. Green** | PVD | Small | 64.5 | 78.1% | 7.0% / yr | +2.5% | 63rd percentile | None |
| **Burlington International** | BTV | Small | 59.9 | 80.9% | 2.9% / yr | +0.0% | 76th percentile | None |
| **Tweed New Haven** | HVN | Small | 58.2 | 77.8% | 15.2% / yr | +1.3% | 47th percentile | None |
| **Manchester-Boston Regional** | MHT | Small | 37.2 | 75.1% | 0.2% / yr | +2.5% | 43rd percentile | None |
| **Bradley International** | BDL | Medium | 66.4 | 81.5% | 1.0% / yr | +2.7% | 45th percentile | None |
| **Boston Logan International** | BOS | Large | 65.5 | 81.0% | 2.5% / yr | +2.5% | 57th percentile | 5 pts *(Harbor-bounded site)* |

### Key Drivers
* **PWM (Small Hub Leader):** Drives its top ranking via strong passenger demand growth (6.1% CAGR adding 208,956 passengers over 3 years) and high catchment area population growth (+4.1%).
* **BDL (Medium Hub Leader):** High capacity utilization (97th percentile vs medium peers) and an 81.5% load factor indicate steady utilization of existing terminal infrastructure.
* **BOS (Large Hub Leader):** Balances strong scale and demand growth, though it carries a 5-point feasibility penalty due to being geographically constrained by Boston Harbor.

### Assumptions and Limits
* **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026 compared to Sep 2022 – Aug 2023; on-time performance from Sep 2025 to Aug 2026; US Census 2025.
* **Scoring Methodology:** Investment Opportunity Score (0–100) weights congestion (25%), demand growth (25%), capacity utilization (20%), scale (15%), and catchment growth (15%), adjusted for site feasibility penalties. Confidence is high for all listed airports except HVN (medium).
* **Scope Note:** Nine nonhub New England airports handling under 0.05% of US passengers were excluded. Construction costs, financing, and airline lease agreements are outside the scope of this data.

## 2. Why does Boston lead the large hubs, and how does Bradley compare?

*PASS · answered by `gemini` in 15.8s · tools: compare_airports · grounding 38/38 figures grounded*

Boston Logan (BOS) is the only large hub in New England, meaning it leads its tier by default, but it scores well (65.5) due to massive passenger scale (20.98 million passengers in the last 12 months) and strong national demand growth percentile (85.6th percentile vs large peers). Bradley International (BDL), a medium hub, achieves a slightly higher absolute score (66.4) driven by exceptionally high capacity utilization (97.1st percentile vs medium peers) and solid load factors.

### Side-by-Side Comparison

| Metric | Boston Logan (BOS) | Bradley International (BDL) |
| :--- | :--- | :--- |
| **FAA Hub Tier** | Large Hub | Medium Hub |
| **Investment Score** | 65.5 *(Ranked 10th among large hubs)* | 66.4 *(Ranked 13th among medium hubs)* |
| **Passengers (12m)** | 20,984,982 | 3,188,819 |
| **Added Passengers (3y)** | +1,510,034 | +92,456 |
| **Passenger CAGR (3y)** | 2.5% / yr | 1.0% / yr |
| **Load Factor** | 81.0% | 81.5% |
| **Capacity Utilization (vs peers)** | 70.0th percentile | 97.1st percentile |
| **Demand Growth (vs peers)** | 85.6th percentile | 55.8th percentile |
| **Congestion (vs peers)** | 56.7th percentile | 45.0th percentile |
| **Average Taxi-Out** | 21.6 minutes | 16.1 minutes |
| **15+ Min Departure Delay Rate** | 23.5% | 19.0% |
| **Feasibility Penalty** | 5 points *(Boston Harbor site constraint)* | None |

### Key Differences in Performance
* **Scale & Volume:** BOS operates at a much larger scale (96.2nd percentile nationally) and added over 1.5 million passengers in three years, compared to BDL's addition of 92,456 passengers.
* **Capacity Utilization & Congestion:** BDL exhibits tighter capacity relative to medium-hub peers (97.1st percentile utilization vs BOS's 70.0th percentile). BOS experiences heavier operational friction, reflected in a higher average taxi-out time (21.6 vs 16.1 minutes) and a higher late departure rate (23.5% vs 19.0%).
* **Feasibility Penalties:** BOS incurs a 5-point penalty due to its land-constrained, harbor-bounded footprint, whereas BDL faces no feasibility penalties.

### Assumptions and Limits
* **Peer Grouping Note:** Scores are normalized against peer airports within the same FAA hub tier. Because BOS is a large hub and BDL is a medium hub, their scores reflect performance relative to different peer groups and cannot be directly compared to each other as a cross-tier matchup.
* **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026; on-time performance covers Sep 2025 to Aug 2026. Confidence level is high for both airports.

## 3. Re-rank them with growth weighted much more heavily.

*PASS · answered by `gemini` in 8.3s · tools: rank_airports · grounding 35/35 figures grounded*

When demand growth is weighted much more heavily (50% weight), **Rhode Island T. F. Green International Airport (PVD)** and **Portland International Jetport (PWM)** tie for the top spot among small hubs (score 70.6), while **Tweed New Haven (HVN)** jumps significantly due to its rapid 15.2% annual passenger growth rate.

### New England Airports Ranked by Growth-Heavy Weighting

| Airport | IATA | Hub Tier | Score | Passenger CAGR (3y) | Demand Growth (vs peers) | Load Factor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Boston Logan International** | BOS | Large | 71.4 | 2.5% / yr | 85.6th percentile | 81.0% |
| **Bradley International** | BDL | Medium | 63.9 | 1.0% / yr | 55.8th percentile | 81.5% |
| **Rhode Island T. F. Green** | PVD | Small | 70.6 | 7.0% / yr | 82.2nd percentile | 78.1% |
| **Portland International Jetport** | PWM | Small | 70.6 | 6.1% / yr | 73.7405th percentile | 81.7% |
| **Tweed New Haven** | HVN | Small | 70.1 | 15.2% / yr | 93.6th percentile | 77.8% |
| **Patrick Leahy Burlington** | BTV | Small | 53.5 | 2.9% / yr | 51.3th percentile | 80.9% |
| **Manchester-Boston Regional** | MHT | Small | 34.2 | 0.2% / yr | 22.6th percentile | 75.1% |

### Key Shifts from Growth Weighting
* **Small Hub Shift:** PVD and PWM now share the lead among small hubs with identical scores of 70.6, buoyed by robust 7.0% and 6.1% annual passenger growth rates respectively.
* **Tweed New Haven (HVN):** HVN moves up close to the lead in the small hub tier (score 70.1) because its 15.2% compound annual passenger growth rate pushes its national demand growth percentile to the 93.6th percentile.
* **Tier Isolation:** As before, scores are evaluated against peer airports within the same hub tier and cannot be compared across tiers (e.g. BOS leads the large tier and BDL leads the medium tier within their respective peer groups).

### Assumptions and Limits
* **Custom Weights Used:** Demand growth: 50%, Catchment growth: 15%, Scale: 15%, Capacity utilization: 10%, Congestion: 10%. 
* **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026 vs Sep 2022 – Aug 2023. Confidence level is high for all airports except HVN (medium).

## 4. Compare LA and Santa Ana airport congestion levels.

*PASS · answered by `gemini` in 26.3s · tools: find_airports, find_airports, compare_airports · grounding 21/21 figures grounded*

Los Angeles International Airport (LAX) and John Wayne Airport in Santa Ana (SNA) show moderate congestion levels, with SNA experiencing higher congestion relative to its medium-hub peers (60.7th percentile) than LAX does relative to large hubs (37.5th percentile).

### Congestion and Operational Comparison

| Metric | Los Angeles (LAX) | Santa Ana (SNA) |
| :--- | :--- | :--- |
| **FAA Hub Tier** | Large Hub | Medium Hub |
| **Congestion Percentile (vs peers)** | 37.5th percentile | 60.7th percentile |
| **Average Taxi-Out** | 18.2 minutes | 16.1 minutes |
| **National Airspace (NAS) Cancellation Rate** | 0.13% | 0.19% |
| **15+ Min Departure Delay Rate** | 20.4% | 20.4% |
| **Operations per Runway / Year** | 133,410 | 51,447 |
| **Feasibility Penalty** | None | 15 points *(Nighttime curfew & annual passenger cap)* |

### Key Differences
* **Peer-Relative Congestion:** SNA scores higher on peer-relative congestion (60.7th percentile) than LAX (37.5th percentile), indicating tighter operational friction among medium-hub peers.
* **Raw Operational Metrics:** LAX handles significantly greater intensity with 133,410 operations per runway compared to SNA's 51,447, resulting in a longer average taxi-out (18.2 vs 16.1 minutes). Both share an identical 20.4% late departure rate.
* **Constraints:** SNA carries a substantial 15-point feasibility penalty due to its mandatory nighttime curfew and court-settled annual passenger cap, limiting expansion flexibility.

### Assumptions and Limits
* **Airport Identification:** "LA" resolved to Los Angeles International (LAX) and Santa Ana resolved to John Wayne Airport (SNA).
* **Data Period:** T-100 traffic data covers Sep 2025 – Aug 2026; on-time performance covers Sep 2025 to Aug 2026. Confidence level is high for both airports.

## 5. What is the percentage of long haul flights out of Anchorage airport?

*PASS · answered by `gemini` in 23.3s · tools: find_airports, long_haul_share · grounding 10/10 figures grounded*

At Ted Stevens Anchorage International Airport (ANC), **2.7%** of passenger flight departures (or **5.9%** when weighted by passenger volume) are long-haul flights of 3,000 miles or more. When including all-cargo flights, the share of long-haul departures rises to **29.2%**.

### Long-Haul Flight Breakdown (3,000+ Miles)

| Flight Category | Long-Haul Share | Total Departures |
| :--- | :--- | :--- |
| **Passenger Flights** *(aircraft configured for passengers)* | 2.7% | 39,542 |
| **Passenger Volume** *(passengers on long-haul flights)* | 5.9% | — |
| **All Flights** *(includes cargo freighters)* | 29.2% | 87,705 |

### Assumptions and Limits
* **Definition:** Long-haul is defined as flight segments of 3,000+ miles. At a 2,500-mile threshold, passenger flight long-haul share is 9.7% and all-flight share is 41.1%.
* **Data Period:** BTS T-100 Segment data for Sep 2025 – Aug 2026. Confidence level is high.

## 6. What about passenger flights only?

*PASS · answered by `gemini` in 17.0s · tools: none · grounding 5/5 figures grounded*

> Corrected 1 figure(s) that matched no tool result.

For passenger flights only out of Anchorage (ANC), **2.7%** of departures are long-haul (3,000+ miles), which accounts for **5.9%** of all departing passengers. 

### Passenger Flight Long-Haul Breakdown

| Metric | Passenger Flights |
| :--- | :--- |
| **Long-Haul Share (Flights)** | 2.7% |
| **Long-Haul Share (Passengers)** | 5.9% |
| **Distance Threshold** | 3,000+ miles |

### Assumptions and Limits
* **Definition:** Long-haul is defined as flight segments of 3,000+ miles. If lowered to a 2,500-mile threshold, the long-haul passenger flight share is **9.7%**.
* **Data Period:** BTS T-100 Segment data covering Sep 2025 – Aug 2026. Confidence level is high.

## 7. What is the unmet flight demand in SFO airport and why?

*PASS · answered by `gemini` in 26.2s · tools: find_airports, unmet_demand · grounding 20/20 figures grounded*

San Francisco International Airport (SFO) shows moderate signals of unmet passenger demand, driven by high load factors and operational congestion.

### Unmet Demand Signals at SFO

| Metric | Value |
| :--- | :--- |
| **Overall Load Factor** | 81.6% *(80th percentile vs large hub peers)* |
| **Extra Seats Needed (to reach 80% load factor target)** | 662,487 seats |
| **15+ Minute Departure Delay Rate** | 25.1% |
| **Average Taxi-Out Time** | 23.1 minutes |
| **Airspace-System (NAS) Cancellation Rate** | 0.2% |
| **Total Completion Rate** | 99.0% |

### Why Unmet Demand Exists (Drivers & Fullest Routes)
* **High Load Factors:** SFO's overall passenger load factor sits at 81.6% (ranking in the 80th percentile among large hub peers). 
* **Fullest Routes:** The highest-load routes feature even tighter capacity, led by Doha (DOH) at 92.5%, Newark (EWR) at 90.3%, Fort Lauderdale (FLL) at 89.2%, and Miami (MIA) at 89.1%.
* **Operational Constraints:** Congestion indicators show a congestion percentile of 61.7th vs large peers, accompanied by an average taxi-out time of 23.1 minutes and a 25.1% late departure rate.

*(General Aviation Background: SFO's tightly spaced parallel runways frequently experience capacity constraints and delays during adverse weather and low-visibility conditions.)*

### Assumptions and Limits
* **Proxies for Unmet Demand:** Unmet demand is not observed directly; proxies include high load factors, delays, and airspace cancellations. 
* **Seat Gap Definition:** The seat gap (662,487 seats) is an order-of-magnitude estimate representing the seats needed to bring the load factor down to a target 80.0%.
* **Data Period:** T-100 traffic data and on-time performance cover Sep 2025 – Aug 2026. Confidence level is high.

## 8. How do you calculate the investment score?

*PASS · answered by `gemini` in 16.8s · tools: explain_methodology · grounding 12/12 figures grounded*

The **Investment Opportunity Score (0–100)** is calculated as a weighted sum of five key performance indicator (KPI) percentiles, minus any site feasibility penalties. 

### 1. The Five Core KPIs (Evaluated vs. Peers)
Each airport is scored relative to its peer group within the same **FAA hub tier** (large, medium, small, nonhub) to ensure fair comparisons:
* **Congestion (25% weight):** Combines average taxi-out time, 15+ minute late departure rate, NAS (airport/airspace) cancellation rate, and operations per runway.
* **Demand Growth (25% weight):** Combines 3-year passenger CAGR (vs. hub peers) and absolute passengers added over 3 years (vs. all US airports).
* **Capacity Utilization (20% weight):** Measured by passenger load factor (passengers divided by seats).
* **Scale (15% weight):** National log-scale rank of annual departing passengers.
* **Catchment Growth (15% weight):** Population change within 60 miles since 2020 based on US Census county estimates.

*(Note: Alternative weighting profiles are available, such as growth-heavy or congestion-heavy configurations).*

### 2. Peer Grouping and Normalization
Scores are calculated using percentile ranks (0–100) within each FAA hub tier. Because scores are relative to hub size, **scores are only comparable within the same tier** and should never be compared across tiers (e.g. comparing a large hub score directly to a small hub score).

### 3. Feasibility Penalties
Penalties are subtracted from the weighted percentile score for airports with known structural, legal, or physical expansion bottlenecks (e.g., -15 for SNA due to curfews and passenger caps, or -5 for BOS due to harbor boundaries).

### Assumptions and Limits
* **Universe:** Covers US airports with 10,000+ scheduled departing passengers a year (charter and business-jet-only airports are excluded).
* **Out of Scope:** Construction costs, airport revenues/financials, airline lease terms, and FAA official forecasts are outside the scope of this model.
* **Confidence Levels:** High confidence requires all KPIs and 10+ months of on-time data; medium requires missing one KPI or fewer on-time months.

## 9. What would the terminal expansion at SFO cost?

*PASS · answered by `gemini` in 7.0s · tools: none · grounding 0/0 figures grounded*

I cannot answer that question because construction costs, capital expenditure projections, and airport financial data are outside the scope of the data and tools available to me. 

To evaluate construction costs, you would need engineering cost estimates, architectural plans, local contractor pricing data, and SFO's capital improvement program (CIP) financial disclosures or bond offering documents.
