# Spec

What the repo shows and the command that checks it.

| Claim | Command |
|---|---|
| Exact McNemar, bootstrap CI and MDE behave as designed on synthetic pairs | `python3 -m pytest -q tests/test_stats.py` |
| Contamination checks flag planted exact, near-duplicate and span leaks | `python3 -m pytest -q tests/test_contam.py` |
| The gate exits 1 on the shipped planted leaks and the README tables match its output | `python3 -m pytest -q tests/test_gate.py` |
| Four planted defects and one clean control are told apart by the selftest | `python3 -m evalvalidity --selftest` |
| Data and README tables rebuild from fixed seeds with no diff | `make regen` |
| Single-line bugs in the source are caught by the tests | `make mutants` |
| Full local check | `make test` |
