from app.analytics import build_market_view, calculate_net_margin
from app.db import connect, init_db, insert_observation, save_fee_schedule, upsert_asset


def test_net_margin_calculation_is_fee_adjusted():
    result = calculate_net_margin(100, 120, 0.0, 0.05, 0.01, 0.0)
    assert result["known"] is True
    assert result["net_sale_proceeds"] == 112.86
    assert result["net_profit"] == 12.86
    assert result["net_roi_pct"] == 12.86


def test_missing_fee_is_unknown_not_zero():
    result = calculate_net_margin(100, 120, 0.0, 0.05, None)
    assert result["known"] is False
    assert result["net_profit"] is None
    assert "withdrawal_fee_rate" in result["missing_fees"]


def test_market_view_builds_cross_market_candidate(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    with connect(db_path) as conn:
        asset_id = upsert_asset(conn, "Test Skin (Field-Tested)")
        insert_observation(conn, asset_id=asset_id, marketplace="CSFloat", observation_type="listing",
                           external_id="ask-1", price=90, currency="USD", observed_at="2026-01-01T00:00:00+00:00",
                           data_mode="live")
        insert_observation(conn, asset_id=asset_id, marketplace="Skinport", observation_type="sales_stat",
                           external_id="median-30d", price=110, currency="USD", observed_at="2026-01-01T00:00:00+00:00",
                           period="30d", sales_volume=90, data_mode="live")
        save_fee_schedule(conn, "CSFloat", {"buy_fee_rate": 0.0, "sell_fee_rate": 0.02,
                                             "withdrawal_fee_rate": 0.01, "status": "configured"})
        save_fee_schedule(conn, "Skinport", {"buy_fee_rate": 0.0, "sell_fee_rate": 0.08,
                                              "withdrawal_fee_rate": 0.02, "status": "configured"})
        view = build_market_view(conn)
    assert view["summary"]["tracked_assets"] == 1
    assert len(view["opportunities"]) == 1
    candidate = view["opportunities"][0]
    assert candidate["buy_marketplace"] == "CSFloat"
    assert candidate["sell_reference_marketplace"] == "Skinport"
    assert candidate["net_profit"] == 9.18
    assert candidate["fees_configured"] is True


def test_currency_mismatch_does_not_create_cross_market_opportunity(tmp_path):
    db_path = tmp_path / "currency.db"
    init_db(db_path)
    with connect(db_path) as conn:
        asset_id = upsert_asset(conn, "Currency Test")
        insert_observation(conn, asset_id=asset_id, marketplace="Market A", observation_type="listing",
                           external_id="a", price=10, currency="USD", observed_at="2026-01-01T00:00:00Z")
        insert_observation(conn, asset_id=asset_id, marketplace="Market B", observation_type="sales_stat",
                           external_id="b", price=10, currency="EUR", observed_at="2026-01-01T00:00:00Z",
                           period="30d", sales_volume=10)
        view = build_market_view(conn)
    assert view["opportunities"] == []
