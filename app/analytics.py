from __future__ import annotations

import math
import sqlite3
from collections import defaultdict
from typing import Any


def _latest(rows: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [r for r in rows if r["observation_type"] == kind]


def calculate_net_margin(buy_price: float, sell_price: float, buy_fee_rate: float | None,
                         sell_fee_rate: float | None, withdrawal_fee_rate: float | None,
                         fixed_cost: float = 0.0) -> dict[str, Any]:
    """Return fee-adjusted proceeds. A missing fee means margin is unknown, not zero."""
    missing = [name for name, value in (
        ("buy_fee_rate", buy_fee_rate), ("sell_fee_rate", sell_fee_rate),
        ("withdrawal_fee_rate", withdrawal_fee_rate),
    ) if value is None]
    if missing:
        return {"known": False, "missing_fees": missing, "net_profit": None, "net_roi_pct": None}
    gross_buy = buy_price * (1 + float(buy_fee_rate))
    # Treat withdrawal as a percentage applied to proceeds after the marketplace sale fee.
    net_sale = sell_price * (1 - float(sell_fee_rate)) * (1 - float(withdrawal_fee_rate))
    profit = net_sale - gross_buy - fixed_cost
    return {
        "known": True,
        "missing_fees": [],
        "gross_buy_cost": round(gross_buy, 2),
        "net_sale_proceeds": round(net_sale, 2),
        "net_profit": round(profit, 2),
        "net_roi_pct": round((profit / gross_buy) * 100, 2) if gross_buy else None,
    }


def _liquidity_score(volume_30d: int | None, listing_count: int) -> int | None:
    if volume_30d is None:
        return None
    daily_sales = max(0.0, volume_30d / 30)
    turnover = daily_sales / max(1, listing_count)
    # A transparent heuristic, not a probability of sale. Saturating transform avoids
    # scores being dominated by a single very large market.
    volume_component = min(1.0, math.log1p(daily_sales) / math.log1p(100))
    turnover_component = min(1.0, math.log1p(turnover * 100) / math.log1p(100))
    return round(100 * (0.65 * volume_component + 0.35 * turnover_component))


def build_market_view(conn: sqlite3.Connection) -> dict[str, Any]:
    assets = [dict(r) for r in conn.execute("SELECT * FROM assets ORDER BY canonical_name").fetchall()]
    fees = {r["marketplace"]: dict(r) for r in conn.execute("SELECT * FROM fee_schedules").fetchall()}
    output: list[dict[str, Any]] = []
    all_opps: list[dict[str, Any]] = []
    for asset in assets:
        obs_rows = conn.execute(
            """SELECT o.* FROM observations o WHERE o.asset_id=?
            ORDER BY o.observed_at DESC, o.id DESC""", (asset["id"],)
        ).fetchall()
        observations = [dict(r) for r in obs_rows]
        by_market: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in observations:
            by_market[item["marketplace"]].append(item)

        market_data: list[dict[str, Any]] = []
        listing_candidates: list[dict[str, Any]] = []
        exit_candidates: list[dict[str, Any]] = []
        total_listings = 0
        volume_30d: int | None = None
        for market, entries in by_market.items():
            listings = _latest(entries, "listing")
            # Listings are snapshots. Only count observations from the most recent source poll
            # for the market to avoid counting historical duplicates as live supply.
            current_listings: list[dict[str, Any]] = []
            if listings:
                latest_stamp = max(x["observed_at"] for x in listings)
                current_listings = [x for x in listings if x["observed_at"] == latest_stamp]
            sale_stats = _latest(entries, "sales_stat")
            latest_stats: dict[str, dict[str, Any]] = {}
            for row in sale_stats:
                period = row.get("period") or "unknown"
                if period not in latest_stats or row["observed_at"] > latest_stats[period]["observed_at"]:
                    latest_stats[period] = row
            stats_30 = latest_stats.get("30d")
            if stats_30 and stats_30.get("sales_volume") is not None:
                volume_30d = max(volume_30d or 0, int(stats_30["sales_volume"]))
            total_listings += len(current_listings)
            low_ask = min(current_listings, key=lambda x: x["price"]) if current_listings else None
            seven = latest_stats.get("7d")
            thirty = latest_stats.get("30d")
            market_data.append({
                "marketplace": market,
                "listing_count": len(current_listings),
                "low_ask": low_ask["price"] if low_ask else None,
                "currency": low_ask["currency"] if low_ask else (thirty["currency"] if thirty else "USD"),
                "median_7d": seven["price"] if seven else None,
                "median_30d": thirty["price"] if thirty else None,
                "volume_30d": thirty["sales_volume"] if thirty else None,
                "observed_at": max([x["observed_at"] for x in entries], default=None),
                "data_mode": (low_ask or thirty or {}).get("data_mode", "unknown"),
            })
            if low_ask:
                listing_candidates.append({"marketplace": market, "price": low_ask["price"], "currency": low_ask["currency"], "data_mode": low_ask["data_mode"], "observed_at": low_ask["observed_at"]})
            # Use recent completed sales median as a reference exit, not an executable bid.
            if thirty and thirty["price"] > 0:
                exit_candidates.append({"marketplace": market, "price": thirty["price"], "currency": thirty["currency"], "period": "30d", "sales_volume": thirty.get("sales_volume"), "data_mode": thirty["data_mode"], "observed_at": thirty["observed_at"]})

        opportunity: dict[str, Any] | None = None
        for buy in sorted(listing_candidates, key=lambda x: x["price"]):
            for exit_ref in sorted(exit_candidates, key=lambda x: x["price"], reverse=True):
                if buy["marketplace"] == exit_ref["marketplace"] or buy["currency"] != exit_ref["currency"]:
                    continue
                buy_fee = fees.get(buy["marketplace"], {})
                sell_fee = fees.get(exit_ref["marketplace"], {})
                margin = calculate_net_margin(
                    buy["price"], exit_ref["price"], buy_fee.get("buy_fee_rate"),
                    sell_fee.get("sell_fee_rate"), sell_fee.get("withdrawal_fee_rate"),
                    float(sell_fee.get("fixed_cost") or 0),
                )
                candidate = {
                    "buy_marketplace": buy["marketplace"], "buy_price": buy["price"],
                    "sell_reference_marketplace": exit_ref["marketplace"],
                    "sell_reference_price": exit_ref["price"],
                    "exit_reference_type": "30-day median completed-sale statistic (not an executable bid)",
                    **margin,
                    "fee_assumptions": bool(buy_fee.get("is_assumption") or sell_fee.get("is_assumption")),
                    "fees_configured": margin["known"],
                    "buy_observed_at": buy["observed_at"],
                    "sell_reference_observed_at": exit_ref["observed_at"],
                    "currency": buy["currency"],
                }
                if opportunity is None or (candidate.get("net_profit") is not None and (opportunity.get("net_profit") is None or candidate["net_profit"] > opportunity["net_profit"])):
                    opportunity = candidate
        score = _liquidity_score(volume_30d, total_listings)
        asset_view = {
            "id": asset["id"], "game": asset["game"], "canonical_name": asset["canonical_name"],
            "marketplaces": sorted(market_data, key=lambda x: x["marketplace"]),
            "listing_count": total_listings, "volume_30d": volume_30d,
            "liquidity_score": score,
            "opportunity": opportunity,
            "last_observed_at": max([x["observed_at"] for x in observations], default=None),
            "data_modes": sorted({x["data_mode"] for x in observations}),
        }
        output.append(asset_view)
        if opportunity:
            all_opps.append({"asset_id": asset["id"], "asset": asset["canonical_name"], **opportunity, "liquidity_score": score, "data_modes": asset_view["data_modes"], "last_observed_at": asset_view["last_observed_at"]})

    all_opps.sort(key=lambda x: (x["net_profit"] is not None, x["net_profit"] or -1), reverse=True)
    observed_modes = {mode for asset in output for mode in asset["data_modes"]}
    if observed_modes == {"demo"}:
        overall_mode = "demo"
    elif "demo" in observed_modes and len(observed_modes) > 1:
        overall_mode = "mixed"
    else:
        overall_mode = "live/imported"
    return {
        "assets": output,
        "opportunities": all_opps,
        "summary": {
            "tracked_assets": len(assets),
            "marketplaces_observed": len({m["marketplace"] for a in output for m in a["marketplaces"]}),
            "observed_listings": sum(a["listing_count"] for a in output),
            "configured_opportunities": sum(1 for x in all_opps if x["fees_configured"]),
            "last_updated": max([a["last_observed_at"] for a in output if a["last_observed_at"]], default=None),
            "data_mode": overall_mode,
        },
    }


def build_insights(market_view: dict[str, Any]) -> list[dict[str, Any]]:
    """Deterministic, evidence-linked insights. No unsupported causal stories."""
    insights: list[dict[str, Any]] = []
    for asset in market_view["assets"]:
        opp = asset.get("opportunity")
        if not opp:
            continue
        evidence = {
            "asset": asset["canonical_name"],
            "buy_marketplace": opp["buy_marketplace"],
            "buy_price": opp["buy_price"],
            "reference_marketplace": opp["sell_reference_marketplace"],
            "reference_price": opp["sell_reference_price"],
            "reference_type": opp["exit_reference_type"],
            "last_observed_at": asset["last_observed_at"],
            "liquidity_score": asset["liquidity_score"],
        }
        if not opp["fees_configured"]:
            headline = f"{asset['canonical_name']}: fee data incomplete"
            body = "A cross-market price difference is visible, but net profitability cannot be calculated because one or more fee inputs are missing. Configure source-specific purchase, sale and withdrawal costs before treating this as an opportunity."
            risk = "High: fee schedule incomplete; sale reference is not an executable bid."
            confidence = "Low"
        else:
            profit = opp["net_profit"]
            headline = f"{asset['canonical_name']}: indicative net profit ${profit:.2f}" if profit is not None else f"{asset['canonical_name']}: margin unavailable"
            body = (f"The lowest observed ask is ${opp['buy_price']:.2f} on {opp['buy_marketplace']}. "
                    f"The 30-day median completed-sale reference is ${opp['sell_reference_price']:.2f} on "
                    f"{opp['sell_reference_marketplace']}. After configured fees, the model estimates "
                    f"${profit:.2f} net ({opp['net_roi_pct']:.2f}% ROI). This is a historical benchmark, "
                    "not a guaranteed or immediately executable exit.")
            risk = "Fee assumptions are illustrative." if opp["fee_assumptions"] else "Sale reference is historical, not an executable bid; verify order depth and settlement constraints."
            confidence = "Low" if opp["fee_assumptions"] else "Medium"
        insights.append({"headline": headline, "summary": body, "risk": risk, "confidence": confidence, "evidence": evidence, "generated_by": "deterministic-evidence-template"})
    return insights[:20]
