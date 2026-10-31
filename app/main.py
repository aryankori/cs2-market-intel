from pathlib import Path
from typing import Any
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.db import connect, init_db, get_setting_fees, save_fee_schedule
from app.analytics import build_market_view, build_insights
from app.ingestion import run_ingestion, ingestion_status
from app.alerts import evaluate_opportunity_alerts, list_alerts, acknowledge_alert

load_dotenv()
STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Market Intelligence Platform", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

class FeeInput(BaseModel):
    buy_fee_rate: float | None = Field(None, ge=0, le=1)
    sell_fee_rate: float | None = Field(None, ge=0, le=1)
    withdrawal_fee_rate: float | None = Field(None, ge=0, le=1)
    fixed_cost: float = Field(0, ge=0)
    currency: str = "USD"
    status: str = "configured"
    is_assumption: bool = False
    notes: str = ""

@app.on_event("startup")
def startup():
    init_db()

def view() -> dict[str, Any]:
    with connect() as db:
        return build_market_view(db)

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "market-intelligence", "version": "0.1.0"}

@app.get("/api/summary")
def summary(): return view()["summary"]
@app.get("/api/assets")
def assets(): return view()["assets"]
@app.get("/api/opportunities")
def opportunities(): return view()["opportunities"]
@app.get("/api/insights")
def insights(): return build_insights(view())
@app.get("/api/fees")
def fees():
    with connect() as db: return get_setting_fees(db)
@app.put("/api/fees/{marketplace}")
def put_fees(marketplace: str, payload: FeeInput):
    if not marketplace.strip() or len(marketplace) > 80: raise HTTPException(400, "Invalid marketplace name")
    if payload.currency.upper() != "USD": raise HTTPException(400, "Only USD comparison is supported")
    data = payload.model_dump(); data["currency"] = "USD"
    with connect() as db:
        save_fee_schedule(db, marketplace.strip(), data)
        return get_setting_fees(db)[marketplace.strip()]
@app.get("/api/assets/{asset_id}/history")
def history(asset_id: int):
    with connect() as db:
        asset = db.execute("SELECT * FROM assets WHERE id=?", (asset_id,)).fetchone()
        if not asset: raise HTTPException(404, "Asset not found")
        rows = db.execute("SELECT marketplace, observation_type, price, currency, observed_at, period, sales_volume, data_mode FROM observations WHERE asset_id=? ORDER BY observed_at", (asset_id,)).fetchall()
        return {"asset": asset["canonical_name"], "observations": [dict(r) for r in rows]}
@app.get("/api/ingestion/runs")
def ingestion_runs(): return ingestion_status()
@app.post("/api/ingestion/run")
async def ingest(source: str = "csfloat", limit: int = 50):
    if not 1 <= limit <= 50: raise HTTPException(400, "limit must be 1..50")
    return await run_ingestion(source, limit)
@app.get("/api/alerts")
def alerts(): return list_alerts()
@app.post("/api/alerts/evaluate")
def evaluate(min_net_profit: float = 5.0):
    if not 0 <= min_net_profit <= 1_000_000: raise HTTPException(400, "Invalid minimum profit")
    return evaluate_opportunity_alerts(min_net_profit=min_net_profit)
@app.post("/api/alerts/{alert_id}/acknowledge")
def acknowledge(alert_id: int):
    if not acknowledge_alert(alert_id): raise HTTPException(404, "Alert not found")
    return {"success": True}
