# CS2 Market Intel

Tracks CS2 skin prices on CSFloat and Skinport, compares the cheapest listing with the 30-day median sale price, and shows what would be left after fees.

![Dashboard with demo data: eight CS2 skins with the asking price, sale reference, net profit, return and liquidity](docs/dashboard.png)

The screenshot shows the built-in demo data, not real prices.

## Why it exists

A Counter-Strike 2 skin can look cheap on one marketplace and dear on another, but the gap often disappears once buying, selling and withdrawal fees are counted. This prototype collects prices from two marketplaces, keeps the time of every observation, and only shows a profit figure when all the fees are known. It is a research tool. It does not trade, and it never touches a Steam account.

## Install

Requirements: Python 3.11 or newer.

Windows PowerShell:

```powershell
git clone https://github.com/aryankori/cs2-market-intel.git
cd cs2-market-intel
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

macOS or Linux:

```sh
git clone https://github.com/aryankori/cs2-market-intel.git
cd cs2-market-intel
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Usage

Load the demo data and start the app:

```sh
python -m app.seed_demo
uvicorn app.main:app --reload
```

```text
Seeded 8 synthetic CS2 assets. All seeded observations are labelled data_mode='demo'.
```

Open http://127.0.0.1:8000 for the dashboard, or http://127.0.0.1:8000/docs for the API docs. Skip the first command to start with an empty database.

Ask the API for a summary:

```sh
curl http://127.0.0.1:8000/api/summary
```

```json
{"tracked_assets":8,"marketplaces_observed":2,"observed_listings":59,"configured_opportunities":8,"last_updated":"2026-12-22T15:40:49.863627+00:00","data_mode":"demo"}
```

### Collect live prices

Use the buttons on the dashboard, or call the API while the app is running:

```sh
curl -X POST "http://127.0.0.1:8000/api/ingestion/run?source=csfloat&limit=50"
curl -X POST "http://127.0.0.1:8000/api/ingestion/run?source=skinport"
```

- CSFloat: active buy-now listings, one page of up to 50 per request.
- Skinport: totals of completed sales. Requests are spaced out because the endpoint is rate-limited.

Collection only runs when you start it. Check each provider's current terms before relying on the data. See the [data source review](docs/DATA_SOURCES.md).

### API

| Endpoint | What it does |
|---|---|
| `GET /api/health` | Health check |
| `GET /api/summary` | Dashboard totals |
| `GET /api/assets` | Tracked skins |
| `GET /api/assets/{id}/history` | Price history of one skin |
| `GET /api/opportunities` | Price gaps between the two marketplaces |
| `GET /api/insights` | Short written summaries with their evidence |
| `GET /api/fees`, `PUT /api/fees/{marketplace}` | Read or set the fees |
| `POST /api/ingestion/run` | Collect from one source |
| `GET /api/ingestion/runs` | Past collection runs |
| `GET /api/alerts` | Alerts inside the app |
| `POST /api/alerts/evaluate` | Look for new alerts |
| `POST /api/alerts/{id}/acknowledge` | Mark an alert as seen |

## Limits

- A 30-day median sale price is a past reference, not an offer you can sell into.
- Skins are matched by market name only. Float, paint seed and stickers are not compared.
- US dollars only.
- If a fee is unknown, no profit is shown. It is never treated as zero.
- The demo prices and demo fees are made up.
- No trading, no automatic schedule, no outside notifications, no user accounts.

## Project structure

```text
app/main.py        FastAPI app and routes
app/adapters/      CSFloat and Skinport clients
app/ingestion.py   collects prices and stores them
app/analytics.py   margins after fees and the liquidity score
app/alerts.py      alerts and freshness checks
app/db.py          SQLite storage
app/seed_demo.py   demo data
app/static/        the dashboard page
config/            example fee schedule
docs/              method, architecture and data sources
tests/             tests
```

## Tests

```sh
python -m pytest -q
```

## Tech stack

- Python, FastAPI and Uvicorn
- SQLite
- One HTML page for the dashboard, with no build step

## Status

experiment. The demo, dashboard, API and tests work. More detail: [method](docs/METHODOLOGY.md), [architecture](docs/ARCHITECTURE.md), [product proposal](docs/PRODUCT_PROPOSAL.md) and [AI contract](docs/AI_CONTRACT.md).

## Licence

No licence: all rights reserved.
