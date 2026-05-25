"""
WSN Ingest API.

Endpoints:
  GET  /health           — liveness + DB ping
  POST /api/readings     — store a typed reading
  GET  /api/readings     — query readings (used by Grafana and the notebook)
"""

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Query

from .db import ensure_indexes, get_db
from .models import Reading
from .sht11 import humidity_pct, temperature_c


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await ensure_indexes()
    yield


app = FastAPI(title="WSN Ingest API", lifespan=lifespan)


@app.get("/health")
async def health():
    try:
        await get_db().command("ping")
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(503, f"DB unreachable: {e}")


@app.post("/api/readings", status_code=201)
async def insert_reading(reading: Reading):
    temp_c = temperature_c(reading.temp_raw)
    doc = {
        "node_id": reading.node_id,
        "count": reading.count,
        "temp_c": temp_c,
        "humidity_pct": humidity_pct(reading.humidity_raw, temp_c),
        "photo_active_raw": reading.photo_active_raw,
        "total_solar_raw": reading.total_solar_raw,
        "timestamp": reading.timestamp or datetime.now(timezone.utc),
    }
    await get_db().readings.insert_one(doc)
    return {"ok": True}


@app.get("/api/readings")
async def query_readings(
    node_id: Optional[int] = None,
    minutes: Optional[int] = Query(None, ge=1),
    since: Optional[datetime] = None,
    until: Optional[datetime] = None,
    limit: int = Query(1000, ge=1, le=100_000),
):
    q: dict = {}
    if node_id is not None:
        q["node_id"] = node_id

    time_q: dict = {}
    if minutes is not None:
        time_q["$gte"] = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    if since is not None:
        time_q["$gte"] = since
    if until is not None:
        time_q["$lte"] = until
    if time_q:
        q["timestamp"] = time_q

    cur = get_db().readings.find(q, {"_id": 0}).sort("timestamp", -1).limit(limit)
    return await cur.to_list(length=limit)
