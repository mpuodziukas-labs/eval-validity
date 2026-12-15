#!/usr/bin/env python3
# prevents: a test suite that stays green while the source it covers is broken
"""Plant single-line bugs one at a time; every one must make the tests fail.
The source file is restored in a finally block."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = [sys.executable, "-m", "pytest", "-q", "-x"]
MUTANTS = [
    ("evalvalidity/stats.py", "return min(1.0, 2 * tail / 2 ** n)", "return min(1.0, tail / 2 ** n)"),
    ("evalvalidity/stats.py", "if m > cfg[\"max_mde\"]:", "if m < cfg[\"max_mde\"]:"),
    ("evalvalidity/contam.py", "s = unicodedata.normalize(\"NFKC\", s).lower()", "s = unicodedata.normalize(\"NFKC\", s)"),
    ("evalvalidity/contam.py", "elif rate >= cfg[\"ngram_flag\"]:", "elif rate > 1.0:"),
    ("evalvalidity/gate.py", "\"exit\": 1 if failures else 0", "\"exit\": 0"),
]


def main():
    caught = 0
    for rel, old, new in MUTANTS:
        path = os.path.join(ROOT, rel)
        with open(path) as f:
            orig = f.read()
        if orig.count(old) != 1:
            print("mutant anchor not found exactly once: %s %r" % (rel, old))
            return 2
        try:
            with open(path, "w") as f:
                f.write(orig.replace(old, new))
            rc = subprocess.run(TESTS, cwd=ROOT, capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")).returncode
        finally:
            with open(path, "w") as f:
                f.write(orig)
        print("%s: %s" % (rel, "caught" if rc else "SURVIVED"))
        caught += rc != 0
    print("mutants %d/%d caught" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
