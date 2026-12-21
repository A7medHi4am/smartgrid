import os
import time

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://grid:grid@db:5432/grid")
WATER_LEAK_M3_PER_HOUR = float(os.environ.get("WATER_LEAK_THRESHOLD", "5.0"))
POWER_SURGE_KWH_PER_HOUR = float(os.environ.get("POWER_SURGE_THRESHOLD", "10.0"))

app = FastAPI(title="Smart Grid Telemetry API")


def conn():
    return psycopg.connect(DATABASE_URL)


@app.on_event("startup")
def init_db():
    for _ in range(30):
        try:
            with conn() as c:
                c.execute(
                    """CREATE TABLE IF NOT EXISTS readings (
                        id SERIAL PRIMARY KEY,
                        meter_id TEXT NOT NULL,
                        kwh DOUBLE PRECISION NOT NULL,
                        water_m3 DOUBLE PRECISION NOT NULL,
                        ts TIMESTAMPTZ DEFAULT now())"""
                )
                c.execute(
                    """CREATE TABLE IF NOT EXISTS alerts (
                        id SERIAL PRIMARY KEY,
                        meter_id TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        value DOUBLE PRECISION NOT NULL,
                        ts TIMESTAMPTZ DEFAULT now())"""
                )
            return
        except psycopg.OperationalError:
            time.sleep(2)
    raise RuntimeError("database not reachable")


class Reading(BaseModel):
    meter_id: str
    kwh: float
    water_m3: float


@app.get("/health")
def health():
    with conn() as c:
        c.execute("SELECT 1")
    return {"status": "ok"}


@app.post("/readings")
def add_reading(r: Reading):
    if r.kwh < 0 or r.water_m3 < 0:
        raise HTTPException(400, "negative values not allowed")
    alerts = []
    if r.water_m3 > WATER_LEAK_M3_PER_HOUR:
        alerts.append(("WATER_LEAK", r.water_m3))
    if r.kwh > POWER_SURGE_KWH_PER_HOUR:
        alerts.append(("POWER_SURGE", r.kwh))
    with conn() as c:
        c.execute(
            "INSERT INTO readings (meter_id, kwh, water_m3) VALUES (%s,%s,%s)",
            (r.meter_id, r.kwh, r.water_m3),
        )
        for kind, value in alerts:
            c.execute(
                "INSERT INTO alerts (meter_id, kind, value) VALUES (%s,%s,%s)",
                (r.meter_id, kind, value),
            )
    return {"stored": True, "alerts": [a[0] for a in alerts]}


@app.get("/alerts")
def list_alerts():
    with conn() as c:
        rows = c.execute(
            "SELECT meter_id, kind, value, ts FROM alerts ORDER BY ts DESC LIMIT 20"
        ).fetchall()
    return [
        {"meter_id": m, "kind": k, "value": v, "ts": t.isoformat()} for m, k, v, t in rows
    ]


@app.get("/stats")
def stats():
    with conn() as c:
        n, kwh, water = c.execute(
            "SELECT count(*), coalesce(sum(kwh),0), coalesce(sum(water_m3),0) FROM readings"
        ).fetchone()
        meters = c.execute("SELECT count(DISTINCT meter_id) FROM readings").fetchone()[0]
    return {"readings": n, "meters": meters, "total_kwh": kwh, "total_water_m3": water}


def tiered_bill(kwh: float) -> float:
    tiers = [(100, 0.05), (200, 0.08), (float("inf"), 0.12)]
    bill, remaining = 0.0, kwh
    for size, rate in tiers:
        used = min(remaining, size)
        bill += used * rate
        remaining -= used
        if remaining <= 0:
            break
    return round(bill, 2)


@app.get("/bill/{meter_id}")
def bill(meter_id: str):
    with conn() as c:
        kwh, water = c.execute(
            "SELECT coalesce(sum(kwh),0), coalesce(sum(water_m3),0) FROM readings WHERE meter_id=%s",
            (meter_id,),
        ).fetchone()
    return {
        "meter_id": meter_id,
        "kwh": kwh,
        "water_m3": water,
        "electricity_bill": tiered_bill(kwh),
        "water_bill": round(water * 0.5, 2),
    }


@app.get("/")
def dashboard():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))
