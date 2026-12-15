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


SEEDS = 5
SEED_STEP = 1000003  # block s uses seeds cfg seed + s * SEED_STEP + i, so blocks do not overlap


def run(cfg, count=COUNT, n=N, mcnemar=stats.mcnemar_exact, block=0):
    """Return (false positives, pairs, bound) over `count` null pairs of seed block `block`."""
    k = 0
    for i in range(count):
        p = gen_data.pair(cfg["seed"] + block * SEED_STEP + i, n, 0.75, 0.75, "null", False)
        k += mcnemar(p["a"], p["b"]) < cfg["alpha"]
    return k, count, binom_quantile(count, cfg["alpha"], 0.975)


def run_seeds(cfg, seeds=SEEDS, count=COUNT, mcnemar=stats.mcnemar_exact):
    """Return (false positives per seed block, pairs per block, bound)."""
    runs = [run(cfg, count, N, mcnemar, b) for b in range(seeds)]
    return [r[0] for r in runs], count, runs[0][2]


def report(cfg, mcnemar=stats.mcnemar_exact):
    """Return (per-seed lines, summary line). The summary ends PASS only if every seed is inside the bound."""
    ks, count, bound = run_seeds(cfg, mcnemar=mcnemar)
    rows = ["calibration seed %d: false positives %d/%d (bound %d)" % (b, k, count, bound)
            for b, k in enumerate(ks)]
    ok = all(k <= bound for k in ks)
    return rows, ("calibration: false positives min %d max %d of %d per seed over %d seeds at alpha %s, "
                  "97.5%% bound for a valid test %d %s"
                  % (min(ks), max(ks), count, len(ks), cfg["alpha"], bound, "PASS" if ok else "FAIL"))


def line(cfg):
    return report(cfg)[1]


def main(cfg, mcnemar=stats.mcnemar_exact):
    rows, out = report(cfg, mcnemar)
    print("\n".join(rows + [out]))
    return 0 if out.endswith("PASS") else 1
