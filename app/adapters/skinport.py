from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import time

import httpx

BASE_URL = "https://api.skinport.com/v1/sales/history"
SOURCE_URL = "https://docs.skinport.com/sales/history"
PERIODS = {"last_24_hours": "24h", "last_7_days": "7d", "last_30_days": "30d", "last_90_days": "90d"}
_LAST_REQUEST_MONOTONIC: float | None = None
_MIN_REQUEST_INTERVAL_SECONDS = 38.0  # Conservative guard for 8 calls / 5 minutes.


class SkinportAdapter:
    """Read-only adapter for Skinport's public aggregated sales-history endpoint."""

    name = "Skinport"

    def __init__(self, currency: str = "USD", timeout: float = 25.0) -> None:
        self.currency = currency.upper()
        if self.currency != "USD":
            raise ValueError("The prototype currently supports USD-only cross-market comparisons; configure Skinport currency as USD.")
        self.timeout = timeout

    async def fetch_history(self, market_hash_names: list[str] | None = None) -> list[dict[str, Any]]:
        global _LAST_REQUEST_MONOTONIC
        now = time.monotonic()
        if _LAST_REQUEST_MONOTONIC is not None and now - _LAST_REQUEST_MONOTONIC < _MIN_REQUEST_INTERVAL_SECONDS:
            remaining = _MIN_REQUEST_INTERVAL_SECONDS - (now - _LAST_REQUEST_MONOTONIC)
            raise RuntimeError(f"Skinport local rate-limit guard: retry in about {remaining:.0f} seconds.")
        _LAST_REQUEST_MONOTONIC = now
        params: dict[str, Any] = {"app_id": 730, "currency": self.currency}
        if market_hash_names:
            params["market_hash_name"] = ",".join(market_hash_names)
        headers = {
            "User-Agent": "MarketIntelPrototype/0.1 (read-only research client)",
            "Accept": "application/json",
            "Accept-Encoding": "br",
        }
        async with httpx.AsyncClient(timeout=self.timeout, headers=headers) as client:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            payload = response.json()
        rows = payload if isinstance(payload, list) else payload.get("data", []) if isinstance(payload, dict) else []
        observed_at = datetime.now(timezone.utc).isoformat()
        normalized: list[dict[str, Any]] = []
        for raw in rows:
            if not isinstance(raw, dict) or not raw.get("market_hash_name"):
                continue
            for field, period in PERIODS.items():
                stats = raw.get(field) or {}
                median_price = stats.get("median")
                if median_price is None:
                    continue
                normalized.append({
                    "market_hash_name": str(raw["market_hash_name"]),
                    "period": period,
                    "price": float(median_price),
                    "currency": str(raw.get("currency") or self.currency),
                    "sales_volume": int(stats.get("volume") or 0),
                    "observed_at": observed_at,
                    "metadata": {"min": stats.get("min"), "max": stats.get("max"), "avg": stats.get("avg")},
                    "source_url": SOURCE_URL,
                })
        return normalized
