"""Simulate A/B tests with a look every day and compare stopping rules.

Each experiment: two arms, `daily` visitors per arm per day, `days` days, conversion rates
base (A) and base*(1+lift) (B). A look at day k uses all data so far. Policies:

- fixed:      look once, on the last day, declare a winner if |z| >= 1.96.
- peek:       look every day, stop at the first day |z| >= 1.96.
- bonferroni: look every day, stop when |z| >= critical value for alpha / days.
- obf:        look every day, stop when |z| >= c * sqrt(days / k) (O'Brien-Fleming-style
              shape, tight early and looser late). The constant c is found by simulating
              no-effect experiments so the overall false-positive rate is about 5%.
"""
import numpy as np

from . import stats

POLICIES = {
    "fixed": "Look once at the end",
    "peek": "Look daily, stop at p < 0.05",
    "bonferroni": "Look daily, p < 0.05 / days",
    "obf": "Look daily, strict early (O'Brien-Fleming style)",
}
ALPHA = 0.05
_C_CACHE = {}


def simulate_z(seed, sims, base, lift, daily, days):
    rng = np.random.default_rng(seed)
    a = rng.binomial(daily, base, size=(sims, days)).cumsum(axis=1)
    b = rng.binomial(daily, min(0.999, base * (1 + lift)), size=(sims, days)).cumsum(axis=1)
    n = daily * np.arange(1, days + 1)
    return stats.z_stat(a, n, b, n)


def _null_z_normal(sims, days, seed):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(sims, days)).cumsum(axis=1) / np.sqrt(np.arange(1, days + 1))


def obf_constant(days, alpha=ALPHA):
    """c such that P(any |z_k| >= c*sqrt(days/k)) = alpha under no effect (normal approximation, 40000 sims)."""
    if days in _C_CACHE:
        return _C_CACHE[days]
    z = np.abs(_null_z_normal(40000, days, 12345))
    scale = np.sqrt(days / np.arange(1, days + 1))
    ratio = (z / scale).max(axis=1)          # smallest c at which each experiment would still cross
    c = float(np.quantile(ratio, 1 - alpha))
    _C_CACHE[days] = c
    return c


def boundaries(days):
    zc = stats.z_crit(ALPHA)
    zb = stats.z_crit(ALPHA / days)
    c = obf_constant(days)
    return {"fixed": [None] * (days - 1) + [zc],
            "peek": [zc] * days,
            "bonferroni": [zb] * days,
            "obf": [c * np.sqrt(days / k) for k in range(1, days + 1)]}


def decide(z, days):
    """For each policy, return (declared, stop_day) arrays over the experiments."""
    az = np.abs(z)
    out = {}
    for name, bound in boundaries(days).items():
        thr = np.array([np.inf if x is None else x for x in bound])
        hit = az >= thr
        any_hit = hit.any(axis=1)
        stop = np.where(any_hit, hit.argmax(axis=1) + 1, days)
        out[name] = (any_hit, stop)
    return out


def run(seed=1, sims=2000, base=0.10, lift=0.0, daily=200, days=14, paths=12):
    z = simulate_z(seed, sims, base, lift, daily, days)
    dec = decide(z, days)
    wrong_dir = {}
    res = {}
    for name, (hit, stop) in dec.items():
        res[name] = {"declared_pct": float(hit.mean() * 100), "avg_stop_day": float(stop.mean())}
    bnd = boundaries(days)
    return {"base": base, "lift": lift, "daily": daily, "days": days, "sims": sims, "seed": seed,
            "results": res,
            "paths": [[round(float(v), 3) for v in row] for row in z[:paths]],
            "boundaries": {k: [None if x is None else round(float(x), 3) for x in v] for k, v in bnd.items()}}
