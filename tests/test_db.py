from app.db import connect, init_db, upsert_asset


def test_asset_upsert_is_idempotent(tmp_path):
    db_path = tmp_path / "asset.db"
    init_db(db_path)
    with connect(db_path) as conn:
        first = upsert_asset(conn, "AK-47 | Redline (Field-Tested)")
        second = upsert_asset(conn, "AK-47 | Redline (Field-Tested)")
        count = conn.execute("SELECT COUNT(*) AS n FROM assets").fetchone()["n"]
    assert first == second
    assert count == 1
