from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

BASE_URL = "https://csfloat.com/api/v1/listings"
SOURCE_URL = "https://docs.csfloat.com/"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class CSFloatAdapter:
    """Read-only adapter for CSFloat's documented active-listings endpoint."""

    name = "CSFloat"

    def __init__(self, api_key: str | None = None, timeout: float = 20.0) -> None:
        self.api_key = api_key
        self.timeout = timeout

    async def fetch_listings(self, limit: int = 50, market_hash_name: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": max(1, min(int(limit), 50)), "sort_by": "lowest_price", "type": "buy_now"}
        if market_hash_name:
            params["market_hash_name"] = market_hash_name
        headers = {"User-Agent": "MarketIntelPrototype/0.1 (read-only research client)", "Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = self.api_key
        async with httpx.AsyncClient(timeout=self.timeout, headers=headers) as client:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            payload = response.json()
        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict):
            rows = payload.get("data") or payload.get("listings") or []
        else:
            rows = []
        observed_at = _now()
        normalized = []
        for raw in rows:
            if not isinstance(raw, dict):
                continue
            item = raw.get("item") or {}
            name = item.get("market_hash_name") or raw.get("market_hash_name")
            cents = raw.get("price")
            if cents is None or not name:
                continue
            # CSFloat documents listing price as integer cents (USD).
            normalized.append({
                "market_hash_name": str(name),
                "external_id": str(raw.get("id") or ""),
                "price": float(cents) / 100.0,
                "currency": "USD",
                "observed_at": observed_at,
                "metadata": {
                    "float_value": item.get("float_value"),
                    "paint_seed": item.get("paint_seed"),
                    "paint_index": item.get("paint_index"),
                    "def_index": item.get("def_index"),
                    "is_stattrak": item.get("is_stattrak"),
                    "is_souvenir": item.get("is_souvenir"),
                    "wear_name": item.get("wear_name"),
                    "listing_type": raw.get("type"),
                },
                "source_url": SOURCE_URL,
            })
        return normalized
