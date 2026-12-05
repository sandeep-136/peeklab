import json
import os

from . import sim

LIFTS = [0.0, 0.05, 0.10, 0.20]


def run(sims=4000, base=0.10, daily=200, days=14):
    out = {}
    for lift in LIFTS:
        r = sim.run(seed=7, sims=sims, base=base, lift=lift, daily=daily, days=days, paths=0)
        out[str(lift)] = r["results"]
    return {"sims": sims, "base": base, "daily": daily, "days": days, "by_lift": out}


if __name__ == "__main__":
    b = run()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bench.json"), "w") as fh:
        json.dump(b, fh)
    for k, v in b["by_lift"].items():
        print(k, {p: (round(x["declared_pct"], 1), round(x["avg_stop_day"], 1)) for p, x in v.items()})
