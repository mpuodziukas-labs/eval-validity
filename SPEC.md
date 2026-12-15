# Spec

What the repo shows and the command that checks it.

| Claim | Command |
|---|---|
| Exact McNemar, bootstrap CI and MDE behave as designed on synthetic pairs | `python3 -m pytest -q tests/test_stats.py` |
| Contamination checks flag planted exact, near-duplicate and span leaks | `python3 -m pytest -q tests/test_contam.py` |
| The gate exits 1 on the shipped planted leaks and the README tables match its output | `python3 -m pytest -q tests/test_gate.py` |
| Four planted defects and one clean control are told apart by the selftest | `python3 -m evalvalidity --selftest` |
| Data and README tables rebuild from fixed seeds with no diff | `make regen` |
| Fifteen single-line bugs in the source are caught by the tests (`mutation score 15/15`) | `make mutants` |
| Cluster bootstrap CI and design effect; a clustered pair gets `NOT_SIGNIFICANT_CLUSTERED` | `python3 -m pytest -q tests/test_stats.py tests/test_gate.py` |
| Holm correction: 20 null pairs give 0 significant after correction | `python3 -m evalvalidity --pairs data/pairs_many.json` |
| `agreement` flags pairs where the CI and the exact test disagree | `python3 -m pytest -q tests/test_gate.py -k agreement` |
| Clopper-Pearson bounds on false positives and recall | `python3 -m pytest -q tests/test_stats.py -k clopper` |
| Duplicate groups inside the eval set are recovered and give an effective n | `python3 -m pytest -q tests/test_contam.py tests/test_gate.py -k "within or dupes"` |
| The exact McNemar test keeps its false positive count under the binomial bound; a one-tailed test fails | `python3 -m evalvalidity --calibrate` |
| Mutants run on a temp copy and leave the repo untouched | `python3 -m pytest -q tests/test_mutants.py` |
| One false pass and one false fail of the contamination check are reproduced | `make false-pass` and `make false-fail` |
| Full local check | `make test` |
