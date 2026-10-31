# Product proposal: AI-powered Digital Market Intelligence

**Version:** 0.1 · **Initial vertical:** CS2 skins · **Product category:** market intelligence and execution-aware valuation

## Executive thesis

Build an evidence-first system that monitors fragmented digital marketplaces, normalises comparable assets, calculates fee-adjusted price differences, estimates liquidity and flags risks before labelling something an opportunity.

The platform is not a trading bot. A low advertised price is only a candidate. An opportunity is meaningful only when the asset matches, the exit route is accessible, the expected sale value is credible, all costs are known and demand is sufficient.

## Initial user and workflow

**User:** active CS2 traders, inventory operators and marketplace researchers.

**Workflow:** select assets → collect permitted listing and completed-sale observations → resolve identity → compare buy and exit routes → configure fees → inspect margin, liquidity, freshness and risk → create an in-app alert.

## MVP scope

Included in the first prototype:
- Read-only CSFloat active-listing adapter and Skinport aggregate sales-history adapter.
- SQLite observations, asset registry and ingestion-run history.
- Cross-market comparison on an initial `game + market_hash_name` identity key.
- Deterministic fee-adjusted margin with explicit unknown-fee handling.
- A 30-day volume/listing-count liquidity proxy.
- Deterministic, evidence-linked insight summaries.
- Dashboard, JSON API, synthetic demo seed and freshness-gated alerts.

Not yet included: full-market pagination, float/sticker/seed equivalence, live order-book depth, executable bid matching, DMarket, FX conversion, automated scheduling, external alert delivery, production LLM calls, trading or production authentication.

## Product principles

1. **Observed data is not an estimate.** Preserve source, type, timestamp, currency and data mode.
2. **Asks are not bids.** A completed-sale median is a historical benchmark, never an executable exit quote.
3. **Unknown fees are not zero.** Suppress net profit until every required fee is configured.
4. **Comparable means comparable.** Variant mismatch should block a cross-market match.
5. **AI explains; code calculates.** The model must never invent prices or recompute financial arithmetic.
6. **Freshness is part of the signal.** Stale observations should not trigger alerts.

## Key metrics

| Metric | Definition |
|---|---|
| Lowest valid ask | Cheapest observed listing among sufficiently matched items |
| Executable exit | Best compatible bid and available depth, when a supported feed exists |
| Historical sale reference | Median/volume benchmark from completed-sale statistics |
| Net profit / ROI | Net proceeds less buy cost, all fees and settlement/FX costs |
| Sales velocity | Completed sales per unit time, over a stated period |
| Supply | Observed active listings, adjusted for source coverage |
| Liquidity | Initially a heuristic; later calibrated time-to-liquidate |
| Volatility | Dispersion of price returns over a defined window |
| Confidence | Data quality and comparability, not model self-confidence |
| Freshness | Age of each input observation |

## Proposed architecture and technology

| Layer | Prototype | Commercial direction |
|---|---|---|
| UI | Static HTML/CSS/JS | React/Next.js if product scope warrants |
| API | Python + FastAPI | FastAPI service boundaries |
| Ingestion | Async provider adapters | Scheduled workers, retries and per-source backoff |
| Database | SQLite | PostgreSQL; partitioned history if needed |
| Queue | Manual trigger | Redis + worker or managed queue |
| Analytics | Deterministic Python | Versioned metrics, backtests and calibration |
| AI | Template-based insights | Optional LLM behind evidence contract |
| Operations | Local process | Docker, managed DB, logs, monitoring and backups |

## Data plan

Start with documented read-only APIs: [CSFloat API](https://docs.csfloat.com/) for live listing snapshots and [Skinport sales history](https://docs.skinport.com/sales/history) for aggregate sale references. Add providers only after reviewing current access, rate limits, commercial usage and redistribution rights. Steam should remain a separately labelled wallet/reference market until its settlement and terms are modelled. Do not make scraping the default data strategy.

## Trading experience translated into product logic

Real trading requires more than spotting the lowest ask. The system must account for exact exterior and variant, float/paint/sticker premiums, listing depth, recent sales velocity, the actual exit route, fee tiers, cash-out limits, transfer friction, time-to-sale and concentration risk.

Each signal should therefore show an evidence packet: asset match, buy listing and timestamp, exit reference type, fee schedule and assumptions, calculated net proceeds, 7d/30d volume, listing coverage, freshness, confidence and unresolved risks.

## 30 / 60 / 90-day plan

| Period | Deliverable | Acceptance test |
|---|---|---|
| Days 1–30 | Source/terms review, canonical data model, initial adapters, DB and dashboard | Permitted sources ingest; failures and timestamps visible; local demo reproducible |
| Days 31–60 | Variant resolution, fee routes, depth/liquidity, volatility and backtest set | Hand-calculated fee cases pass; identity mismatches blocked; signals replayable |
| Days 61–90 | Alerts, scheduled reports, optional AI narrative, reliability and commercial case | Stale data suppresses alerts; AI claims trace to evidence; opportunities validated against realistic exits |

## Indicative cost envelope

These are **planning estimates, not vendor quotes**. A local prototype can run on developer hardware with open-source software and free API access where permitted.

| Cost category | Discovery prototype | Early hosted pilot |
|---|---:|---:|
| Hosting / database / backups | ₹0–₹2,000 per month | ₹3,000–₹15,000 per month |
| Data access | ₹0 initially; subject to API terms | ₹0–₹50,000+ per month depending on licensed coverage |
| AI inference | ₹0 with deterministic templates | ₹500–₹10,000 per month at low usage |
| Monitoring / email / misc. | ₹0–₹1,000 per month | ₹1,000–₹5,000 per month |
| Engineering and QA | Internal time | Largest cost; depends on team/scope |

The critical commercial cost is reliable, legally usable multi-market data. Obtain provider quotes only after defining asset coverage, polling cadence, history depth, order-book needs, retention and redistribution rights. Budget separately for engineering labour, legal review and security.

## Success measures

- Data completeness and median/p95 freshness by source.
- Manually audited identity-match precision.
- Margin calculation agreement with hand-calculated test cases.
- False-positive rate caused by stale data, variant mismatch or missing cost.
- Predicted versus realised time-to-sale and net proceeds.
- Alert precision after fees, delays and partial/no fills.
- 100% evidence references for factual AI claims.

**Commercial test:** do not claim value from backtested asking-price spreads. Measure realistic, size-aware execution and settlement outcomes.
