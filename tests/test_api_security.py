"""The app has no login, so these checks are what keeps other websites out."""
import json

import pytest
from fastapi.testclient import TestClient

import app.db as db
import app.main as main


@pytest.fixture
def client(tmp_path, monkeypatch):
    real_connect = db.sqlite3.connect
    monkeypatch.setattr(db.sqlite3, "connect", lambda _path, *a, **k: real_connect(tmp_path / "test.db", *a, **k))
    with TestClient(main.app, base_url="http://127.0.0.1:8000", raise_server_exceptions=False) as c:
        yield c


CHANGES = [
    ("POST", "/api/ingestion/run?source=csfloat"),
    ("POST", "/api/alerts/evaluate"),
    ("POST", "/api/alerts/1/acknowledge"),
    ("PUT", "/api/fees/X"),
]


@pytest.mark.parametrize("method,path", CHANGES)
@pytest.mark.parametrize("headers", [
    {"Origin": "https://evil.example"},
    {"Origin": "null"},
    {"Origin": "http://127.0.0.1:9999"},
    {"Sec-Fetch-Site": "cross-site"},
])
def test_other_sites_cannot_make_changes(client, monkeypatch, method, path, headers):
    async def must_not_run(*args, **kwargs):
        raise AssertionError("ingestion ran")
    monkeypatch.setattr(main, "run_ingestion", must_not_run)
    assert client.request(method, path, headers=headers, json={}).status_code == 403


@pytest.mark.parametrize("headers", [
    {},
    {"Origin": "http://127.0.0.1:8000", "Sec-Fetch-Site": "same-origin"},
])
def test_own_page_and_scripts_still_work(client, headers):
    assert client.post("/api/alerts/evaluate", headers=headers).status_code == 200
    assert client.put("/api/fees/X", json={"sell_fee_rate": 0.02}, headers=headers).status_code == 200


def test_unknown_host_name_is_refused(client):
    assert client.get("/api/fees", headers={"Host": "evil.example"}).status_code == 400
    assert client.get("/api/fees", headers={"Host": "localhost:8000"}).status_code == 200


@pytest.mark.parametrize("value", ["1e999", "-1", "1000001"])
def test_bad_fixed_cost_is_refused(client, value):
    client.put("/api/fees/X", content='{"fixed_cost": %s}' % value, headers={"Content-Type": "application/json"})
    r = client.get("/api/fees")
    assert r.status_code == 200
    assert "X" not in r.json()


def test_long_text_is_refused(client):
    assert client.put("/api/fees/X", content=json.dumps({"notes": "a" * 2001})).status_code == 422
