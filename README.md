# Market Intelligence Platform

**A practical, evidence-first digital market intelligence prototype.** CS2 skins are the first vertical; marketplace adapters and analytical logic are designed to be replaceable as the product expands.

> **Current status:** prototype foundation. The dashboard, SQLite persistence, deterministic margin/liquidity calculations, synthetic demo dataset, and read-only CSFloat/Skinport adapters are implemented. Collection is manually triggered. The product does not place orders, execute trades, send external notifications, or guarantee that a historical sale reference can be realised.

## What it does

- Collects CSFloat active buy-now listings (one page, up to 50 records per request).
- Collects Skinport aggregate sales history for tracked items.
- Stores marketplace observations and timestamps in SQLite.
- Compares listing snapshots with historical sale references.
- Calculates indicative net margin only when purchase, sale and withdrawal fees are configured.
- Produces a transparent liquidity proxy and deterministic, evidence-linked summaries.
- Exposes a local dashboard and JSON API.
- Generates deduplicated in-app candidate alerts with freshness checks and acknowledgement.

## Quick start

Requirements: Python 3.11+.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.seed_demo
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.seed_demo
uvicorn app.main:app --reload
```

Skip the seed command to start with an empty database.

## Data and limitations

- **CSFloat:** documented read-only GET listings endpoint; one page of up to 50 results per manual run.
- **Skinport:** documented aggregated sales-history endpoint; current connector requests USD only and applies a conservative local request cooldown.
- Demo observations and demo fee schedules are explicitly labelled synthetic/assumption-based. They are not live prices or verified current fee routes.
- Historical sale medians are reference prices, not executable bids.
- Cross-market comparison uses `game + market_hash_name` as an initial identity key; float, paint seed, sticker and phase matching is incomplete.
- Currency conversion, automated scheduling, email/Telegram delivery, order execution, multi-user auth and a production LLM integration are not implemented. The current insight layer uses deterministic evidence-backed templates.
- Missing fee inputs remain unknown; they are never silently treated as zero.

See [methodology](docs/METHODOLOGY.md), [architecture](docs/ARCHITECTURE.md), [data-source review](docs/DATA_SOURCES.md), [AI contract](docs/AI_CONTRACT.md) and [product proposal](docs/PRODUCT_PROPOSAL.md).

## API overview

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Health |
| `/api/summary` | GET | Summary KPIs |
| `/api/assets` | GET | Tracked assets |
| `/api/assets/{id}/history` | GET | Asset observations |
| `/api/opportunities` | GET | Candidate comparisons |
| `/api/insights` | GET | Evidence summaries |
| `/api/fees` | GET | Fee schedules |
| `/api/fees/{marketplace}` | PUT | Configure marketplace fees |
| `/api/ingestion/run?source=csfloat` | POST | Collect listings |
| `/api/ingestion/run?source=skinport` | POST | Collect sale statistics |
| `/api/ingestion/runs` | GET | Ingestion history |
| `/api/alerts` | GET | Alert records |
| `/api/alerts/evaluate?min_net_profit=5` | POST | Run signal scan |
| `/api/alerts/{id}/acknowledge` | POST | Acknowledge alert |

## Tests

```bash
pytest -q
```

Synthetic demo seed:

```bash
python -m app.seed_demo
```
