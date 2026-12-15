# Control table

Each row maps one command in this repo to a NIST AI RMF 1.0 subcategory. "Maps to" is the author's reading of the subcategory text. It is not a conformity claim. All data is synthetic. Run from the repo root. `$TMPDIR` is any writable directory.

| control | NIST AI RMF id | what it checks | command | expected output |
|---|---|---|---|---|
| Gate holds on planted leaks and claims | MANAGE 1.1 | exits 1 when contaminated items exceed the floor or a significance claim is underpowered or clustered | `python3 -m evalvalidity --out $TMPDIR/results.json` | `gate exit 1` |
| Full local check | MEASURE 2.1 | tests, gate rejection of the planted leaks, byte-identical reruns, selftest, shellcheck | `bash scripts/verify.sh` | `GREEN` |
| Detector selftest | MEASURE 1.1 | four planted defects are each caught and one clean control passes | `python3 -m evalvalidity --selftest` | `selftest 5/5` |
| Mutation check of the tests | MEASURE 1.2 | fifteen single-line bugs are planted one at a time and the tests fail on each | `make mutants` | `mutation score 15/15 (list in scripts/mutants.py)` |
| Calibration of the significance test | MEASURE 2.5 | false positives of the exact McNemar test on 2000 null pairs, for each of 5 seeds, stay under the binomial bound | `python3 -m evalvalidity --calibrate` | `calibration: false positives min 56 max 72 of 2000 per seed over 5 seeds at alpha 0.05, 97.5% bound for a valid test 120 PASS` |
| Many comparisons | MAP 2.3 | Holm correction across 20 null pairs leaves none significant | `python3 -m evalvalidity --pairs data/pairs_many.json` | `many pairs: SIGNIFICANT after Holm 0/20, raw p below alpha 2/20` |
| Known false pass | MAP 2.2 | a paraphrased leak is accepted by the lexical check, documented as a limit | `make false-pass` | `e001 truth=clean verdict=CLEAN ngram_rate=- max_jaccard=-` |
| Known false fail | MAP 2.2 | a clean item sharing a standard passage with the corpus is rejected, documented as a limit | `make false-fail` | `e001 truth=clean verdict=CLEAN ngram_rate=- max_jaccard=-` |
