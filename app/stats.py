"""Two-proportion z-test pieces, numpy only."""
import math

import numpy as np


def norm_sf(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


def p_two_sided(z):
    return 2 * norm_sf(abs(z))


def z_stat(ca, na, cb, nb):
    """Pooled two-proportion z for B minus A. Arrays or scalars. 0 when the pooled rate is 0 or 1."""
    ca, na, cb, nb = (np.asarray(x, float) for x in (ca, na, cb, nb))
    p = (ca + cb) / (na + nb)
    se = np.sqrt(p * (1 - p) * (1 / na + 1 / nb))
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(se > 0, (cb / nb - ca / na) / se, 0.0)
    return z


def z_crit(alpha):
    """Two-sided critical value by bisection on the normal tail."""
    lo, hi = 0.0, 10.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if p_two_sided(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def diff_ci(ca, na, cb, nb, level=0.95):
    pa, pb = ca / na, cb / nb
    se = math.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    z = z_crit(1 - level)
    d = pb - pa
    return d - z * se, d + z * se


def sample_size_per_arm(base, rel_lift, alpha=0.05, power=0.8):
    """Standard approximate n per arm to detect a relative lift with a fixed-horizon test."""
    p1, p2 = base, base * (1 + rel_lift)
    if not (0 < p1 < 1 and 0 < p2 < 1) or p1 == p2:
        raise ValueError("base and lift must give two different rates between 0 and 1")
    za, zb = z_crit(alpha), z_crit(2 * (1 - power))
    pbar = (p1 + p2) / 2
    num = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return int(math.ceil(num / (p2 - p1) ** 2))
