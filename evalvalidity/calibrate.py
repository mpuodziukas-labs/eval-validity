"""Calibrate the significance test itself: on pairs with no true gap, the false positive
count at alpha must stay inside what a valid test at that alpha can produce."""
from . import gen_data, stats

COUNT = 2000  # 400 pairs cannot tell a one-tailed test (about 6% false positives) from a valid one
N = 400


def binom_quantile(n, p, q):
    """Smallest k with P(Bin(n, p) <= k) >= q."""
    pmf = (1 - p) ** n
    cdf = pmf
    for k in range(n):
        if cdf >= q - 1e-12:
            return k
        pmf *= (n - k) / (k + 1) * p / (1 - p)
        cdf += pmf
    return n


def run(cfg, count=COUNT, n=N, mcnemar=stats.mcnemar_exact):
    """Return (false positives, pairs, bound) over `count` null pairs."""
    k = 0
    for i in range(count):
        p = gen_data.pair(cfg["seed"] + i, n, 0.75, 0.75, "null", False)
        k += mcnemar(p["a"], p["b"]) < cfg["alpha"]
    return k, count, binom_quantile(count, cfg["alpha"], 0.975)


def line(cfg):
    k, count, bound = run(cfg)
    return ("calibration: false positives %d/%d at alpha %s, 97.5%% bound for a valid test %d %s"
            % (k, count, cfg["alpha"], bound, "PASS" if k <= bound else "FAIL"))


def main(cfg):
    out = line(cfg)
    print(out)
    return 0 if out.endswith("PASS") else 1
