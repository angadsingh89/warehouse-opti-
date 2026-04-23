> Built a fulfillment allocation simulator across 5 warehouses and 10 cities — modeled 3 stockout scenarios across 300 orders, quantified a 105% increase in avg delivery distance and 5% SLA degradation under dual warehouse failure, and generated 4 data-backed supply chain recommendations.

# Myntra Fulfillment Allocation Case Study

## 1. Problem Statement

An e-commerce platform like Myntra has to make a fulfillment decision for every order in seconds: which warehouse should ship this order to meet delivery promise while keeping logistics costs under control. This is not just an operations problem; it directly affects customer trust because the promised delivery date shown in-app is only as good as the underlying allocation logic.

The core product question is: how resilient is the allocation strategy when warehouses lose availability due to stockouts? Specifically, what happens to same-day or next-day SLA adherence, routing behavior, and delivery distance when one or more nodes in the warehouse network go offline?

## 2. Methodology

The simulation uses a weighted scoring approach to rank all warehouses that still have stock for each incoming order:

- Distance (50%): closer warehouse receives a higher score because proximity generally translates to faster delivery and lower line-haul cost.
- SLA Match (30%): a same-region warehouse receives full SLA score, reflecting higher confidence in meeting next-day promises shown on the Myntra app.
- Stock Health (20%): warehouses with healthier inventory are prioritized to avoid draining one node too early while capacity remains underused elsewhere.

Each candidate warehouse gets a final score:

`Score = (0.5 * distance_score) + (0.3 * SLA_score) + (0.2 * stock_score)`

Distance is computed using the Haversine formula, which estimates great-circle distance between two latitude/longitude points on Earth.

From a PM lens, this model balances customer experience (promise accuracy), speed (distance), and network durability (inventory balancing) instead of optimizing only for nearest-node routing.

## 3. Simulation Design

The simulation runs 300 orders across 10 customer cities with weighted demand to mirror real-world concentration in major metros. Mumbai and Delhi together represent 50% of demand, reflecting how Indian e-commerce order volume is disproportionately concentrated in top urban clusters.

300 orders are used as a compressed but directional view of demand behavior over a mid-sized sale window, enough to stress-test allocation dynamics under inventory constraints.

Three scenarios were tested:

- Scenario A: all 5 warehouses active.
- Scenario B: Hyderabad warehouse starts with 0 stock.
- Scenario C: Hyderabad and Kolkata warehouses both start with 0 stock.

This setup isolates the impact of single-node and dual-node failures on SLA and routing outcomes.

## 4. Results & Key Metrics

| Metric | Scenario A: All Active | Scenario B: Hyderabad OOS | Scenario C: Hyderabad + Kolkata OOS |
| --- | ---: | ---: | ---: |
| Total Orders | 300 | 300 | 300 |
| Same-day SLA % | 100% | 100% | 95% |
| Rerouted % | 0% | 0% | 2.67% |
| Avg Distance (km) | 89.33 | 96.91 | 183.88 |
| Mumbai Fulfillment | 117 | 110 | 107 |
| Delhi Fulfillment | 95 | 83 | 105 |
| Bengaluru Fulfillment | 61 | 87 | 88 |
| Kolkata Fulfillment | 13 | 20 | 0 |
| Hyderabad Fulfillment | 14 | 0 | 0 |
| Notable Reroute Pair | None | None | Kolkata -> Bengaluru (8) |

### Key Findings

1. **Single warehouse failure was absorbed cleanly (Scenario B).**  
   So what: the scoring framework is resilient to isolated node failure and can maintain SLA without immediate customer-facing degradation.

2. **Dual failure materially destabilized the network (Scenario C).**  
   So what: average fulfillment distance jumped 105% (89 km -> 183 km), signaling sharp cost inflation and slower delivery risk even before larger-scale disruption.

3. **Kolkata demand emerged as the most vulnerable pocket.**  
   So what: 8 Kolkata orders rerouted to Bengaluru indicates East India fallback is too distant, exposing systemic coverage weakness.

## 5. Insights & Recommendations

1. **Hyderabad inventory fragility**
   - Observation: Hyderabad started with only 90 units and is fully absent in Scenarios B and C.
   - Impact: a single busy sale period can remove South-zone redundancy and increase pressure on Bengaluru.
   - Recommendation: set an automated replenishment trigger at 30 units for Hyderabad with priority transfer from nearby supply nodes.
   - Success Metric: Hyderabad stockout incidents per month and percentage of South orders fulfilled by Hyderabad stay above a defined floor (for example, >15% in normal demand weeks).

2. **East India structural under-service**
   - Observation: when Kolkata is unavailable, Kolkata-city orders are rerouted to Bengaluru, a 1500+ km fallback.
   - Impact: long-haul fulfillment threatens delivery promise, raises shipment cost, and increases variability in customer experience.
   - Recommendation: raise Kolkata safety stock and define a nearer East fallback strategy (micro-hub or partner node) before peak events.
   - Success Metric: East-zone average fulfillment distance and East reroute rate decline quarter-over-quarter.

3. **Mumbai concentration risk**
   - Observation: Mumbai handled 117/300 orders in Scenario A (~39% of total fulfillment).
   - Impact: heavy concentration creates a single-point-of-failure risk and can cascade rapidly if Mumbai inventory or operations are disrupted.
   - Recommendation: cap city-level concentration through allocation guardrails and proactively shift marginal orders to Delhi/Bengaluru when utilization crosses threshold.
   - Success Metric: maximum single-warehouse share of total orders remains below a target cap (for example, <30% in business-as-usual periods).

4. **Scoring model signal gap**
   - Observation: current model uses distance, regional SLA fit, and stock, but not real-time carrier capacity.
   - Impact: allocation can still fail operationally if the selected warehouse lacks courier pickup bandwidth at dispatch time.
   - Recommendation: add courier partner availability as a fourth scoring factor (dynamic weight) to improve delivery-promise reliability.
   - Success Metric: promise-to-delivery adherence improves and dispatch delay rate decreases after introducing courier-capacity-aware scoring.

## 6. Limitations & Next Steps

### Current Model Limitations

- Routing is city-level, not pincode-level.
- SLA is region-proxy based, not tied to actual courier lane performance.
- Return logistics and reverse pickup constraints are excluded.
- Seasonal demand spikes and campaign-day volatility are not modeled.
- Split shipments (multi-item, multi-node fulfillment) are not included.

### Practical PM Next Steps

- Integrate simulation logic with live WMS and inventory movement data.
- Replay this model on historical order streams for calibration and validation.
- Add cost-per-shipment as an explicit scoring factor to measure trade-offs between speed and margin.
- Track model output against real SLA outcomes and continuously retune factor weights.
