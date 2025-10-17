# main.py
import os, time, requests, json
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

UPSTREAM_URL = os.getenv("UPSTREAM_URL",
    "https://api.open-meteo.com/v1/forecast?latitude=6.93&longitude=79.85&hourly=temperature_2m")
CACHE_TTL = int(os.getenv("CACHE_TTL", "30"))
_cache = {"ts": 0.0, "data": None}

app = FastAPI(title="Public Data Proxy", version="1.0.0")

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/data")
def data():
    now = time.time()
    if _cache["data"] and (now - _cache["ts"] < CACHE_TTL):
        out = {"cached": True, "payload": _cache["data"]}
    else:
        try:
            r = requests.get(UPSTREAM_URL, timeout=8)
            r.raise_for_status()
            payload = r.json()
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"upstream error: {e}")
        _cache["ts"] = now
        _cache["data"] = payload
        out = {"cached": False, "payload": payload}

    # ALWAYS pretty-print
    return PlainTextResponse(json.dumps(out, indent=2), media_type="application/json")
