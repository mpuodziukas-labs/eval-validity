#!/usr/bin/env python3
# prevents: a test suite that stays green while the source it covers is broken
"""Plant single-line bugs one at a time in a temp copy of the repo; every one must
make the tests fail. The real tree is never written."""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPY = ["evalvalidity", "tests", "data", "examples", "scripts", "thresholds.json", "pytest.ini",
        "README.md", "SPEC.md", "Makefile"]
TESTS = [sys.executable, "-m", "pytest", "-q", "-x", "--ignore=tests/test_mutants.py"]
MUTANTS = [
    ("evalvalidity/stats.py", "return min(1.0, 2 * tail / 2 ** n)", "return min(1.0, tail / 2 ** n)"),
    ("evalvalidity/stats.py", "if m > cfg[\"max_mde\"]:", "if m < cfg[\"max_mde\"]:"),
    ("evalvalidity/contam.py", "s = unicodedata.normalize(\"NFKC\", s).lower()", "s = unicodedata.normalize(\"NFKC\", s)"),
    ("evalvalidity/contam.py", "elif rate >= cfg[\"ngram_flag\"]:", "elif rate > 1.0:"),
    ("evalvalidity/gate.py", "\"exit\": 1 if failures else 0", "\"exit\": 0"),
    ("evalvalidity/calibrate.py", "binom_quantile(count, cfg[\"alpha\"], 0.975)", "count"),
    ("evalvalidity/stats.py", "min(1.0, (m - rank) * pvalues[i])", "min(1.0, pvalues[i])"),
    ("evalvalidity/stats.py", "\"AGREE\" if (p < cfg[\"alpha\"]) == (lo > 0 or hi < 0) else \"DISAGREE\"", "\"AGREE\""),
    ("evalvalidity/stats.py", "    return (lo + hi) / 2\n\n\ndef clopper_pearson_lower", "    return k / n\n\n\ndef clopper_pearson_lower"),
    ("evalvalidity/contam.py", "est_jaccard(sigs[i], sigs[j]) >= cfg[\"jaccard_dup\"]", "est_jaccard(sigs[i], sigs[j]) >= 0"),
    ("evalvalidity/stats.py", "cluster_sig = clusters is None or clo > 0 or chi < 0", "cluster_sig = True"),
    ("evalvalidity/stats.py", "sums, sizes = _cluster_units(a, b, clusters)",
     "sums, sizes = _cluster_units(a, b, list(range(len(a))))"),
    ("evalvalidity/contam.py", "elif len(normalize(item[\"text\"]).split()) < n:", "elif False:"),
    ("evalvalidity/gate.py", "if share > cfg[\"max_too_short_share\"]:", "if share > 1.0:"),
    ("evalvalidity/calibrate.py", "ok = all(k <= bound for k in ks)", "ok = ks[0] <= bound"),
]


def run_one(rel, old, new, hook=None, pytest_args=()):
    """Plant one mutant in a temp copy, run the tests there, return True if they fail."""
    tmp = tempfile.mkdtemp(prefix="mutant-", dir=os.environ.get("TMPDIR"))
    try:
        for name in COPY:
            src = os.path.join(ROOT, name)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(tmp, name),
                                ignore=shutil.ignore_patterns("__pycache__"))
            elif os.path.exists(src):
                shutil.copy2(src, os.path.join(tmp, name))
        path = os.path.join(tmp, rel)
        with open(path) as f:
            orig = f.read()
        if orig.count(old) != 1:
            raise SystemExit("mutant anchor not found exactly once: %s %r" % (rel, old))
        with open(path, "w") as f:
            f.write(orig.replace(old, new))
        if hook:
            hook(tmp)
        cmd = TESTS + list(pytest_args)
        return subprocess.run(cmd, cwd=tmp, capture_output=True,
                              env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")).returncode != 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    caught = 0
    for rel, old, new in MUTANTS:
        ok = run_one(rel, old, new)
        print("%s: %s" % (rel, "caught" if ok else "SURVIVED"))
        caught += ok
    print("mutants %d/%d caught" % (caught, len(MUTANTS)))
    print("mutation score %d/%d (list in scripts/mutants.py)" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
