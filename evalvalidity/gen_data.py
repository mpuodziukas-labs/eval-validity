"""Seeded SYNTHETIC data: per-item results for three model pairs, an eval set and a
corpus with planted leaks. Nothing here comes from a real model or a real dataset."""
import json
import os
import sys

import random

SYL = ["ka", "lo", "mi", "re", "tu", "sa", "ven", "dor", "pil", "qua", "zen", "fro", "bel",
       "nyx", "gar", "hom", "ixi", "jun", "wex", "yol"]
LABEL = "SYNTHETIC"


def vocab(rng, size=400):
    seen, out = set(), []
    while len(out) < size:
        w = "".join(SYL[rng.randrange(len(SYL))] for _ in range(2 + rng.randrange(2)))
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out


def words(rng, voc, n):
    return [voc[rng.randrange(len(voc))] for _ in range(n)]


def sentence(ws):
    return ws[0].capitalize() + " " + " ".join(ws[1:]) + "."


def pair(seed, n, acc_a, acc_b, name, claim):
    rng = random.Random(seed)
    a, b = [], []
    for _ in range(n):
        base = rng.random()
        a.append(1 if base + 0.15 * (rng.random() - 0.5) < acc_a else 0)
        b.append(1 if base + 0.15 * (rng.random() - 0.5) < acc_b else 0)
    return {"name": name, "claim_significant": claim, "independent": True, "a": a, "b": b}


def clustered_pair(seed, name="clustered", claim=True, n_clusters=40, size=10):
    """400 items in 40 clusters of 10 (several questions per passage). A shared per-cluster
    term moves model A against model B for a whole cluster, so items are not independent."""
    rng = random.Random(seed)
    a, b, cl = [], [], []
    for j in range(n_clusters):
        shift = rng.gauss(0, 0.12)
        for _ in range(size):
            base = rng.random()
            a.append(1 if base + 0.15 * (rng.random() - 0.5) < 0.75 + 0.03 + shift else 0)
            b.append(1 if base + 0.15 * (rng.random() - 0.5) < 0.75 else 0)
            cl.append(j)
    return {"name": name, "claim_significant": claim, "a": a, "b": b, "clusters": cl}


# Chosen by find_clustered_seed to show the failure: the item-level test and CI call the gap
# significant while the cluster CI includes 0. It is a planted case, not a typical draw.
CLUSTERED_SEED = 2


def find_clustered_seed(cfg, limit=200):
    """First seed whose item-level McNemar and CI say significant but whose cluster CI covers 0."""
    from . import stats
    for seed in range(1, limit):
        p = clustered_pair(seed)
        a, b, c = p["a"], p["b"], p["clusters"]
        if stats.mcnemar_exact(a, b) >= cfg["alpha"]:
            continue
        lo, hi = stats.paired_bootstrap_ci(a, b, cfg["seed"], cfg["bootstrap_resamples"])
        clo, chi = stats.cluster_bootstrap_ci(a, b, c, cfg["seed"], cfg["bootstrap_resamples"])
        if (lo > 0 or hi < 0) and clo <= 0 <= chi:
            return seed


# 20 pairs with no true gap. Chosen so that a pair has raw p below 0.05 with a CI that excludes 0:
# uncorrected, that pair would be called SIGNIFICANT. Holm must not.
MANY_SEED = 1020


def many_pairs(base=MANY_SEED, count=20):
    return [pair(base + i, 400, 0.75, 0.75, "null_%02d" % i, False) for i in range(count)]


def build_text(seed=11):
    rng = random.Random(seed)
    voc = vocab(rng)
    corpus = [words(rng, voc, 40) for _ in range(200)]
    near_src = [words(rng, voc, 28) for _ in range(3)]
    items = [(sentence(words(rng, voc, 28)), "none") for _ in range(50)]
    for i in range(3):  # exact after normalization: case, spacing, punctuation changed
        items.append(("  ".join(corpus[i]).upper() + "!!", "exact"))
    for i, src in enumerate(near_src):  # one word replaced
        w = list(src)
        w[14] = "zzq" + str(i)
        items.append((sentence(w), "near"))
    for i in range(4):  # 20 copied words inside fresh text
        items.append((sentence(words(rng, voc, 8) + corpus[3 + i][5:25]), "span"))
    corp = [{"id": "c%03d" % i, "label": LABEL, "text": sentence(w)} for i, w in
            enumerate(corpus + near_src)]
    ev = [{"id": "e%03d" % i, "label": LABEL, "text": t, "planted": p}
          for i, (t, p) in enumerate(items)]
    return ev, corp


def build_dupes(seed=21):
    """40 eval items with 3 planted within-set duplicate groups: a pair that is exact after
    normalization (dup_a), a pair with one word changed (dup_b), and a triple (dup_c)."""
    rng = random.Random(seed)
    voc = vocab(rng)
    base = [words(rng, voc, 28) for _ in range(36)]

    def changed(w, i):
        w = list(w)
        w[14] = "zzq" + str(i)
        return sentence(w)

    rows = [(sentence(w), "none") for w in base[3:]]
    rows += [(sentence(base[0]), "dup_a"), ("  ".join(base[0]).upper() + "!!", "dup_a"),
             (sentence(base[1]), "dup_b"), (changed(base[1], 1), "dup_b"),
             (sentence(base[2]), "dup_c"), ("  ".join(base[2]).upper() + "!!", "dup_c"),
             (changed(base[2], 2), "dup_c")]
    rng.shuffle(rows)
    return [{"id": "d%03d" % i, "label": LABEL, "text": t, "planted": p}
            for i, (t, p) in enumerate(rows)]


def main(outdir="data"):
    os.makedirs(outdir, exist_ok=True)
    ev, corp = build_text()
    pairs = [pair(101, 400, 0.78, 0.70, "real_gap", True),
             pair(202, 400, 0.75, 0.75, "no_gap", False),
             pair(303, 30, 0.80, 0.60, "small_n", True),
             clustered_pair(CLUSTERED_SEED)]
    with open(os.path.join(outdir, "pairs.json"), "w") as f:
        f.write(json.dumps({"label": LABEL, "pairs": pairs}, sort_keys=True) + "\n")
    with open(os.path.join(outdir, "pairs_many.json"), "w") as f:
        f.write(json.dumps({"label": LABEL, "pairs": many_pairs()}, sort_keys=True) + "\n")
    for name, rows in (("eval.jsonl", ev), ("corpus.jsonl", corp),
                       ("eval_dupes.jsonl", build_dupes())):
        with open(os.path.join(outdir, name), "w") as f:
            f.write("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


if __name__ == "__main__":
    main(*sys.argv[1:2])
