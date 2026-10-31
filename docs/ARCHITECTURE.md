# Architecture

## Design overview

The prototype follows a modular pipeline:

`Provider API → Adapter → Normalisation → Observation Store → Analytics → Evidence Summary → Dashboard / Alert`

Marketplace adapters are isolated from the market model. The initial CS2 connector is one implementation of a generic provider interface; future verticals should add an asset schema and provider adapter rather than adding marketplace-specific assumptions to the core analytics.

## Components

- **FastAPI (`app/main.py`)**: read-only query endpoints, fee configuration, manual ingestion trigger and alert actions.
- **Adapters (`app/adapters/`)**: HTTP clients that transform provider payloads to a stable internal shape.
- **Ingestion (`app/ingestion.py`)**: provider dispatch, normalisation, persistence and run logging.
- **SQLite (`app/db.py`)**: assets, timestamped observations, fee schedules, alerts and ingestion runs.
- **Analytics (`app/analytics.py`)**: cross-market comparison, fee engine, liquidity proxy and deterministic insights.
- **Alerts (`app/alerts.py`)**: freshness and fee gates, threshold evaluation, six-hour deduplication and acknowledgement.
- **UI (`app/static/`)**: client-side dashboard consuming JSON endpoints.
- **Demo seed (`app/seed_demo.py`)**: synthetic records only; observations are marked `data_mode=demo`.

## Storage model

- `assets`: canonical item key, game and JSON attributes.
- `observations`: asset, marketplace, observation type, external ID, price, currency, observed-at time, period, volume, metadata, data mode and source URL.
- `fee_schedules`: buy, sale, withdrawal and fixed costs; currency; status; assumption flag; notes.
- `alerts`: alert type, severity, message, evidence JSON, created-at and acknowledgement.
- `ingestion_runs`: source, status, record counts, error and start/finish times.

Observations are append-only snapshots. A listing is not a sale; aggregate statistics are not individual trades. Provider payloads should be retained or hashed in a future production store for auditability.

## Data contracts and identity

The current identity key is `game + market_hash_name`. This is intentionally coarse and insufficient for items whose float, paint seed, stickers, charms, phase, pattern or StatTrak status change value. Listing metadata is retained, but true variant-level resolution remains a next milestone.

Every observation carries:
- `marketplace`, `observation_type`, `price`, `currency`
- `observed_at`, optional period and sales volume
- `metadata`, `source_url`, `data_mode`

Values must not be combined across currencies. The current UI and engine support USD-only comparisons.

## Failure and freshness handling

An upstream failure is recorded as an ingestion-run error. Last known observations may remain visible, but alerts require a listing timestamp within 30 minutes and a sales-stat timestamp within 24 hours. The source adapters are read-only and do not authenticate to user accounts or execute transactions.

## Scaling path

1. Replace SQLite with PostgreSQL; retain the observation schema and add effective-dated fee schedules.
2. Add a job queue with per-source scheduling, retry/backoff, circuit breakers and rate-limit coordination.
3. Add provider-specific pagination, incremental collection and raw payload retention.
4. Add market/asset variant identity tables and explicit match confidence.
5. Add depth/order-book events and an execution simulator.
6. Add multi-user tenancy, role-based access, secret management, monitoring, backups and deployment hardening.

Avoid adding TimescaleDB, Redis or microservices until measured write volume or reliability requirements justify them.
