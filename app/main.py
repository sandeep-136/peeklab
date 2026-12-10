import json
import os
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import evaluate, sim, stats

BASE = os.path.dirname(os.path.abspath(__file__))
COMMIT = (os.environ.get("RENDER_GIT_COMMIT") or "dev")[:7]

app = FastAPI(title="Sequential", docs_url=None, redoc_url=None)


class CheckIn(BaseModel):
    a_conv: int
    a_n: int
    b_conv: int
    b_n: int


@lru_cache(maxsize=1)
def _bench():
    path = os.path.join(BASE, "bench.json")
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return evaluate.run()


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/api/health")
def health():
    return {"ok": True, "commit": COMMIT}


@app.get("/api/config")
def config():
    return {"policies": sim.POLICIES, "lifts": evaluate.LIFTS}


@app.get("/api/run")
def run(lift: float = 0.0, daily: int = 200, seed: int = 1, days: int = 14):
    if not 0 <= lift <= 1:
        raise HTTPException(400, "Lift must be between 0 and 1 (0.1 = 10% relative).")
    if not 50 <= daily <= 2000:
        raise HTTPException(400, "Daily visitors per arm must be between 50 and 2000.")
    if not 5 <= days <= 30:
        raise HTTPException(400, "Days must be between 5 and 30.")
    return sim.run(seed=max(1, min(int(seed), 9999)), sims=2000, lift=lift, daily=daily, days=days)


@app.post("/api/check")
def check(b: CheckIn):
    if min(b.a_n, b.b_n) < 30 or max(b.a_n, b.b_n) > 100_000_000:
        raise HTTPException(400, "Each arm needs between 30 and 100,000,000 visitors.")
    if not (0 <= b.a_conv <= b.a_n and 0 <= b.b_conv <= b.b_n):
        raise HTTPException(400, "Conversions must be between 0 and the visitors of that arm.")
    z = float(stats.z_stat(b.a_conv, b.a_n, b.b_conv, b.b_n))
    lo, hi = stats.diff_ci(b.a_conv, b.a_n, b.b_conv, b.b_n)
    return {"rate_a": b.a_conv / b.a_n, "rate_b": b.b_conv / b.b_n, "z": z, "p": stats.p_two_sided(z),
            "diff_ci_95": [lo, hi]}


@app.get("/api/sample-size")
def sample_size(base: float = 0.10, lift: float = 0.10):
    try:
        n = stats.sample_size_per_arm(base, lift)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"base": base, "lift": lift, "per_arm": n, "alpha": 0.05, "power": 0.8}


@app.get("/api/benchmark")
def benchmark():
    return _bench()


app.mount("/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE, "static", "index.html"))
