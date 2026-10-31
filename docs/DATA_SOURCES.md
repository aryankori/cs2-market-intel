# Data sources and access review

This is an engineering source register, not a legal opinion. Public availability does not by itself grant commercial reuse rights. Review current terms, rate limits, attribution, retention and redistribution rules before production use.

| Source | Role | Access / prototype status |
|---|---|---|
| [CSFloat API](https://docs.csfloat.com/) | Active listing snapshots | Read-only `GET /api/v1/listings`; one page, maximum 50 records per manual run. Listing price is interpreted as integer USD cents. |
| [Skinport sales history](https://docs.skinport.com/sales/history) | Aggregate completed-sale statistics | Read-only `GET /v1/sales/history`; USD only in this prototype; stores median and reported volume over 24h/7d/30d/90d. Local guard spaces calls by at least 38 seconds. |
| Steam Community Market | Reference market | Not connected. Keep wallet value distinct from cash proceeds; perform separate API and terms review before integration. |
| DMarket | Additional source candidate | Not connected. Review current authentication, versioning, rate limits, permitted commercial use and data rights first. |
| Licensed multi-market provider | Potential order books and historical trades | Not connected. Evaluate venue coverage, timestamp guarantees, redistribution, depth, retention, support and total cost. |

## Current connector constraints

- CSFloat: one listing page per manual collection; not full-market coverage or full order-book depth.
- Skinport: aggregated statistics, not individual trade records or executable bids. Respect upstream caching and rate limits.
- USD-only: currency conversion is not implemented. Mixed-currency comparisons are rejected.
- No user-account authentication, wallet access, order placement or scraping automation.

## Required provenance

Every production observation should retain provider, endpoint, provider record ID, source URL, collection time, provider event time (if present), price, currency, type, period, volume, raw payload hash, quality flags and data mode (`live`, `demo`, `imported`).

API schemas and access rules can change. Record failed runs, mark stale data and avoid silently presenting last-known values as current. Commercial deployment requires contractual and privacy review for each source.
