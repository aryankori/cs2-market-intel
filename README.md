# Market Intelligence Platform

An evidence-first digital market intelligence prototype. CS2 skins are the first vertical; provider adapters and analytics are designed to be extended to other fragmented digital markets.

> **Prototype status:** FastAPI + SQLite backend, read-only CSFloat and Skinport adapters, synthetic demo seed, fee-adjusted margin engine, liquidity proxy, evidence-linked insights, dashboard and in-app alerts. Ingestion is manually triggered. This is not a trading bot.

## Features

- Collects CSFloat active buy-now listings (one page, up to 50 records per request).
- Collects Skinport aggregate completed-sale statistics.
- Stores timestamped observations and ingestion-run results.
- Compares cheapest observed asks with a 30-day median completed-sale reference.
- Calculates indicative margin only when buy, sale and withdrawal fees are configured.
- Generates a transparent liquidity proxy and deterministic evidence summaries.
- Creates deduplicated in-app alerts with freshness checks and acknowledgement.

## Run locally

Requirements: Python 3.11+.

**Windows PowerShell**
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.seed_demo
uvicorn app.main:app --reload
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.seed_demo
uvicorn app.main:app --reload
```

Dashboard: http://127.0.0.1:8000 · API docs: http://127.0.0.1:8000/docs

Skip `python -m app.seed_demo` to start with an empty database.

## Live data collection

Start the app and use the dashboard's collection controls, or call:

- `POST /api/ingestion/run?source=csfloat&limit=50`
- `POST /api/ingestion/run?source=skinport`

CSFloat's documented listings endpoint is read-only. Skinport's aggregated sales-history endpoint is rate-limited; the adapter spaces requests conservatively. See [data source review](docs/DATA_SOURCES.md). Confirm current provider terms and commercial usage rights before deployment.

## Analytical guardrails

- A completed-sale median is a historical benchmark, **not an executable bid**.
- Initial matching uses `game + market_hash_name`; float, paint seed, stickers and variants are not fully resolved yet.
- USD-only comparisons; FX conversion is not implemented.
- Missing fees remain unknown and suppress net-profit output; they are never silently treated as zero.
- Alerts require a fee-configured candidate, listing age ≤30 minutes and 30-day sales-stat age ≤24 hours. Duplicates are suppressed for six hours.
- Demo observations and demo fee schedules are synthetic assumptions. They must not be mistaken for live market data or verified current fee routes.
- No order execution, trading, Steam account access, automatic scheduling, external notification delivery, production LLM integration or multi-user authentication.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Health check |
| `GET /api/summary` | Dashboard KPIs |
| `GET /api/assets` | Tracked assets |
| `GET /api/assets/{id}/history` | Observation history |
| `GET /api/opportunities` | Cross-market candidates |
| `GET /api/insights` | Evidence summaries |
| `GET /api/fees` / `PUT /api/fees/{marketplace}` | Fee schedule |
| `POST /api/ingestion/run` | Manually collect from a source |
| `GET /api/ingestion/runs` | Ingestion history |
| `GET /api/alerts` | In-app alerts |
| `POST /api/alerts/evaluate` | Run freshness-gated signal scan |
| `POST /api/alerts/{id}/acknowledge` | Acknowledge an alert |

## Tests

```bash
pytest -q
```

See [product proposal](docs/PRODUCT_PROPOSAL.md), [architecture](docs/ARCHITECTURE.md), [methodology](docs/METHODOLOGY.md) and [AI contract](docs/AI_CONTRACT.md).
