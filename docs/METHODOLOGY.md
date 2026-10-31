# Analytical methodology

## 1. Price observations

Keep three concepts separate:
- **Ask:** an active seller's requested price.
- **Bid:** a buyer's offered price; potentially executable subject to size, queue and settlement.
- **Completed-sale statistic:** a historical observation over a stated window.

The prototype compares the cheapest observed ask with a 30-day median completed-sale statistic. This is a **reference-price candidate**, not true executable arbitrage. It must not be described as guaranteed resale value.

## 2. Fee-adjusted margin

For buy price (P_b), sale reference (P_s), buy fee (f_b), sale fee (f_s), withdrawal fee (f_w) and fixed cost (C):

[
GrossBuy=P_b(1+f_b)
]
[
NetProceeds=P_s(1-f_s)(1-f_w)
]
[
NetProfit=NetProceeds-GrossBuy-C
]
[
NetROI=100	imes NetProfit/GrossBuy
]

Fees are decimals (0.02 = 2%). The current engine returns an unknown margin if any required percentage is missing. Production needs route-specific and effective-dated fee schedules, currency conversion, fixed charges, payout costs and restrictions. A wallet balance is not necessarily withdrawable cash.

## 3. Liquidity proxy

The initial 0–100 score uses reported 30-day sales volume and latest observed listing count, with a logarithmic normalisation to reduce domination by large markets. It is a heuristic indicator only. It is not fill probability, order-book depth or a promise of a sale.

A production model should incorporate:
- bid depth at several price levels;
- ask depth and listing turnover;
- price-level queue position and cancellation rates;
- realised time-to-sale distribution;
- proposed trade size and market impact;
- confidence intervals and out-of-sample calibration.

## 4. Price movement and volatility

Timestamped observations are retained. A later volatility model should use consistent sampling windows, log returns, rolling median, median absolute deviation, realised volatility, spread movement and volume anomalies. Stale or invalid observations should be excluded and surfaced as data-quality flags.

An observed price change is a fact. Its cause is a hypothesis until supported by independent evidence. AI must not attribute a move to a patch, creator, manipulation or event without corroborating source material.

## 5. Opportunity gates

A robust signal should pass, in order:

1. **Identity:** variants are economically comparable.
2. **Data quality:** source is permitted, complete and fresh.
3. **Route:** transfer and sale route is accessible for the relevant account and region.
4. **Fees:** all buy, sale, withdrawal, settlement and FX costs are known.
5. **Exit:** bid/depth or a conservative, clearly labelled sale benchmark exists.
6. **Liquidity:** likely demand can absorb the intended size.
7. **Risk:** volatility, settlement delay and concentration are acceptable.

Current prototype covers only a subset: initial name-level identity, USD-only observations, configured fee schedules, historical median and freshness checks.

## 6. Alert logic

An in-app candidate alert requires a fee-configured comparison, minimum net-profit threshold (default $5), listing observation age no greater than 30 minutes and 30-day sales-stat age no greater than 24 hours. Duplicate alerts for an asset/type are suppressed for six hours. These are demo guardrails, not calibrated trading thresholds.

## 7. Evaluation

Build a labelled replay set with stale listings, thin volume, variant mismatches, changed fees, currency mismatches, price spikes, no causal evidence, missing bids and settlement failures. Compare every output with manually calculated expected results. For live evaluation, measure realised net proceeds and time-to-sale rather than headline ask spreads.
