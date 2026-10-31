from __future__ import annotations

from datetime import datetime, timezone

from app.db import connect, init_db, insert_observation, save_fee_schedule, upsert_asset

ITEMS = [
    ("AK-47 | Redline (Field-Tested)", 38.40, 44.80, 46.20, 312),
    ("AWP | Neo-Noir (Field-Tested)", 21.30, 24.10, 23.70, 184),
    ("M4A1-S | Printstream (Minimal Wear)", 104.00, 123.50, 127.00, 96),
    ("USP-S | Kill Confirmed (Field-Tested)", 49.50, 55.00, 57.20, 141),
    ("Desert Eagle | Printstream (Minimal Wear)", 41.20, 45.80, 47.10, 227),
    ("★ Falchion Knife | Doppler (Factory New)", 184.00, 195.00, 201.00, 42),
    ("Glock-18 | Fade (Factory New)", 735.00, 772.00, 785.00, 18),
    ("FAMAS | Waters of Nephthys (Minimal Wear)", 17.80, 20.40, 20.10, 76),
]


def seed() -> None:
    init_db()
    now = datetime.now(timezone.utc)
    with connect() as conn:
        conn.execute("DELETE FROM observations WHERE data_mode='demo'")
        for idx, (name, csfloat_ask, skinport_ask, skinport_median, volume) in enumerate(ITEMS):
            asset_id = upsert_asset(conn, name, attributes={"dataset": "synthetic_demo", "variant_matching": "market_hash_name only"})
            stamp = now.isoformat()
            for market, ask, count in (("CSFloat", csfloat_ask, 3 + idx % 4), ("Skinport", skinport_ask, 2 + idx % 3)):
                for j in range(count):
                    price = ask * (1 + j * 0.003)
                    insert_observation(
                        conn, asset_id=asset_id, marketplace=market, observation_type="listing",
                        external_id=f"demo-{market.lower()}-{idx}-{j}", price=round(price, 2),
                        currency="USD", observed_at=stamp, metadata={"synthetic": True, "float_value": round(0.12 + (idx * 0.013) + j * 0.002, 4)},
                        data_mode="demo", source_url="https://example.invalid/synthetic-demo-data",
                    )
            for market, median_price, v in (("Skinport", skinport_median, volume), ("CSFloat", csfloat_ask * 1.025, max(5, volume // 2))):
                for period, multiplier in (("7d", 0.97), ("30d", 1.0)):
                    insert_observation(
                        conn, asset_id=asset_id, marketplace=market, observation_type="sales_stat",
                        external_id=f"demo-{market.lower()}-{idx}-{period}", price=round(median_price * multiplier, 2),
                        currency="USD", observed_at=stamp, period=period,
                        sales_volume=max(1, round(v * (7 / 30))) if period == "7d" else v,
                        metadata={"synthetic": True, "statistic": "median"}, data_mode="demo",
                        source_url="https://example.invalid/synthetic-demo-data",
                    )
        save_fee_schedule(conn, "CSFloat", {
            "buy_fee_rate": 0.0, "sell_fee_rate": 0.02, "withdrawal_fee_rate": 0.015,
            "fixed_cost": 0.0, "currency": "USD", "status": "demo_assumption", "is_assumption": True,
            "notes": "Demo only: 2% sale fee is shown on CSFloat's public site; 1.5% withdrawal is an illustrative placeholder. Verify applicable method, country and volume tier.",
        })
        save_fee_schedule(conn, "Skinport", {
            "buy_fee_rate": 0.0, "sell_fee_rate": 0.08, "withdrawal_fee_rate": 0.0,
            "fixed_cost": 0.0, "currency": "USD", "status": "demo_assumption", "is_assumption": True,
            "notes": "Demo only: 8% seller fee is an illustrative placeholder, not a verified current Skinport fee. Replace before using live data.",
        })
    print(f"Seeded {len(ITEMS)} synthetic CS2 assets. All seeded observations are labelled data_mode='demo'.")


if __name__ == "__main__":
    seed()
