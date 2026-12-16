# eval-validity

<!-- if-then:begin sha=8f3d8105 -->
Hold an eval claim when the sample is too small, the items cluster or the test set leaks

| if | then | expect |
|---|---|---|
| you want to see the gate hold three planted bad claims | run `python3 -m evalvalidity --out "${TMPDIR:-/tmp}/evalvalidity-results.json"` | exit 1, last lines below |

```text
FAIL underpowered_claim: small_n (n=30, mde=0.2088)
FAIL clustered_claim: clustered (design effect 2.18, cluster CI [-0.0025, +0.0900] includes 0)
FAIL contamination: 10 items above floor 0
gate exit 1
```

| caught | limit |
|---|---|
| a significant claim on 30 items is held as underpowered, with a smallest detectable effect of 0.2088; a claim on clustered items is held, because the cluster CI [-0.0025, +0.0900] includes 0 at design effect 2.18; the gate allows 0 leaked items and found 10 | lexical matching can miss a paraphrased leak |

Exit 1 here is the gate holding this repo's own planted cases. It does not grade any other result.
<!-- if-then:end -->

[![CI](https://github.com/mpuodziukas-labs/eval-validity/actions/workflows/ci.yml/badge.svg)](https://github.com/mpuodziukas-labs/eval-validity/actions/workflows/ci.yml)

Quickstart: `bash scripts/verify.sh` prints `GREEN` (details: [Reproduce](#reproduce)).

Read this as:
- Engineer: [SPEC.md](SPEC.md), every claim with its command.
- Analyst: [docs/risk-brief.md](docs/risk-brief.md), what can go wrong, what is not detected, one false pass and one false fail.
- Auditor: [docs/control-table.md](docs/control-table.md), commands mapped to NIST AI RMF ids, and [docs/decision-memo.md](docs/decision-memo.md), the decision, threshold and action on breach.

Use this gate to decide whether you can trust an eval result before anyone cites it. Scope: paired 0/1 accuracy and lexical leakage only. Standard library only, no network, no model call in CI.

All data in this repository is SYNTHETIC. `evalvalidity/gen_data.py` generates it from fixed seeds, and every record carries `"label": "SYNTHETIC"`. Nothing here measures a real model or a real dataset.

## Quickstart

```
python3 -m pytest -q
```

Planted-bug run: `make selftest` runs `python3 -m evalvalidity --selftest` (four planted defects and one clean control, `selftest 5/5`) and then the mutation run (`mutation score 15/15`). `bash scripts/verify.sh` runs everything.

## Prior art

- Brown et al., 2020, "Language Models are Few-Shot Learners": reports contamination from word 13-gram overlap between benchmark items and training data.
- Shi et al., 2023, "Detecting Pretraining Data from Large Language Models" (Min-K% Prob): infers whether a text was in training data from model token probabilities.
- Miller, 2024, "Adding Error Bars to Evals": statistical treatment of eval scores, including paired differences and clustered items.
- Dietterich, 1998, "Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms": the McNemar test for paired classifier comparison.

What this adds: one gate. The gate runs the paired test, the cluster and Holm corrections and the lexical contamination checks together. It exits 1 on a breach. It tests itself with planted defects.

## Failure modes

Limits first: this repo checks lexical leakage and paired 0/1 accuracy only, on synthetic data.

| how it breaks | how the repo notices | what it does not catch |
|---|---|---|
| Paraphrased leak passes as `CLEAN` | `make false-pass` reproduces it | any leak with no shared 13-gram and Jaccard below 0.7, including translated leaks |
| Clean item sharing boilerplate with the corpus fails the run | `make false-fail` reproduces it | which flagged items are real leaks: a person reads the flagged list |
| Significant claim on too few items or on clustered items | `UNDERPOWERED` and `NOT_SIGNIFICANT_CLUSTERED` fail the gate | clusters nobody supplied: the tool does not infer them |
| The significance test drifts from its nominal error rate | `python3 -m evalvalidity --calibrate` exits 1 above the binomial bound | error structure of real models: calibration covers the shipped null generator only |
| A source bug the tests miss | `make mutants` plants 15 bugs and requires each to fail the tests | bugs outside those 15 |

## Honesty Statement

All data here is synthetic. Fixed seeds generate it, and every record carries the label SYNTHETIC. The author of the detector planted the leaks. The repo measures no real model or dataset. The numbers show that the statistics and the contamination checks recover what the author planted. They also show that the gate exits as designed. They do not show what real leaks or real model comparisons look like. See Limitations.

## What it checks

1. Model A vs model B on per-item 0/1 correctness. The gate runs an exact McNemar test (binomial on the discordant pairs). It adds a seeded paired bootstrap CI on the accuracy difference (10000 resamples). It also reports the minimum detectable effect (MDE) for the observed n and discordant rate. Each pair also gets `agreement`, `AGREE` or `DISAGREE`: whether the CI excluding 0 matches p below alpha. The exact test decides; the bootstrap interval is descriptive. Verdict: `SIGNIFICANT`, `NOT_SIGNIFICANT` or `UNDERPOWERED`. A pair is `UNDERPOWERED` when its MDE exceeds `max_mde` in `thresholds.json`, whatever its p-value. When a pair supplies `clusters` (for example several questions on one passage), the verdict also needs a cluster bootstrap CI that excludes 0. A pair that is significant per item but not per cluster gets `NOT_SIGNIFICANT_CLUSTERED`. The gate also reports the design effect (cluster bootstrap variance over item bootstrap variance). Across all pairs in a run, `SIGNIFICANT` needs the Holm-adjusted p below alpha; `results.json` carries `p_value` (raw) and `p_holm`.
2. Contamination between an eval set and a reference corpus. The gate checks the exact hash after normalization and the per-item word 13-gram overlap rate. It also detects near-duplicates with a hand-written MinHash (128 permutations, word 3-shingles, Jaccard threshold 0.7). Verdict per item: `CLEAN`, `OVERLAP`, `DUPLICATE` or `TOO_SHORT`. An item is `TOO_SHORT` when it has fewer than 13 words. No 13-gram exists then, so an overlap rate of 0 would say nothing. An exact or near copy is still `DUPLICATE`. The report gives counts with exact one-sided Clopper-Pearson bounds, because 0 false positives in 50 clean items is not a rate of zero. The gate groups duplicates inside the eval set (same checks, item against item) and reports an effective n.
3. Gate (`thresholds.json`). The gate exits 1 in four cases. First, contaminated items exceed `contaminated_floor`. Second, `TOO_SHORT` items, which cannot be checked, exceed `contaminated_floor` too, so one unchecked item fails the run. Third, `TOO_SHORT` items exceed `max_too_short_share` (0.1) of the eval set. Fourth, a pair that claims significance is `UNDERPOWERED` or `NOT_SIGNIFICANT_CLUSTERED`. That failure line names the design effect.
4. Calibration of the test itself. `python3 -m evalvalidity --calibrate` counts false positives of the exact McNemar test on null pairs for each of 5 seeds. It prints the count per seed plus min and max. It exits 1 if any seed is above the binomial bound for a valid test at alpha.

## Measured results

Produced by the command below. The tests fail if these tables drift from the measured output.

| pair | n | acc A | acc B | diff | 95% CI | McNemar p | MDE | verdict |
|---|---|---|---|---|---|---|---|---|
| real_gap | 400 | 0.7575 | 0.6700 | +0.0875 | [+0.0575, +0.1175] | 1.048e-08 | 0.0448 | SIGNIFICANT |
| no_gap | 400 | 0.7950 | 0.7925 | +0.0025 | [-0.0175, +0.0225] | 1 | 0.0289 | NOT_SIGNIFICANT |
| small_n | 30 | 0.6000 | 0.4333 | +0.1667 | [+0.0333, +0.3000] | 0.0625 | 0.2088 | UNDERPOWERED |
| clustered | 400 | 0.7950 | 0.7500 | +0.0450 | [+0.0150, +0.0775] | 0.007916 | 0.0454 | NOT_SIGNIFICANT_CLUSTERED |

| pair | McNemar p | Holm p | CI excludes 0 | agreement |
|---|---|---|---|---|
| real_gap | 1.048e-08 | 4.192e-08 | yes | AGREE |
| no_gap | 1 | 1 | no | AGREE |
| small_n | 0.0625 | 0.125 | yes | DISAGREE |
| clustered | 0.007916 | 0.02375 | yes | AGREE |

| clustered pair | item CI | cluster CI | design effect | verdict |
|---|---|---|---|---|
| clustered | [+0.0150, +0.0775] | [-0.0025, +0.0900] | 2.18 | NOT_SIGNIFICANT_CLUSTERED |

| eval items | CLEAN | OVERLAP | DUPLICATE | TOO_SHORT | planted recovered | clean false positives |
|---|---|---|---|---|---|---|
| 60 | 50 | 4 | 6 | 0 | 10/10 | 0 |

| clean false positives | 95% upper bound | planted recovered | 95% lower bound on recall |
|---|---|---|---|
| 0/50 | 5.8% | 10/10 | 74.1% |

eval_dupes: groups 3/3 recovered, effective n 36/40

Calibration of the test itself, from `python3 -m evalvalidity --calibrate` (5 seeds of 2000 null pairs, no true gap, n=400 each): `calibration: false positives min 56 max 72 of 2000 per seed over 5 seeds at alpha 0.05, 97.5% bound for a valid test 120 PASS`. An exact test is conservative, so every count sits below the nominal 5 percent (100 of 2000).

Many comparisons, from `python3 -m evalvalidity --pairs data/pairs_many.json` (20 pairs with no true gap, n=400 each, Holm correction across the 20): `many pairs: SIGNIFICANT after Holm 0/20, raw p below alpha 2/20`. Both raw hits also have a bootstrap CI that excludes 0, so without the correction they would count as significant.

The shipped gate run exits 1 on purpose. The data plants 10 leaks (3 exact after normalization, 3 one-word near-duplicates, 4 items with a 20-word copied span). The pair `small_n` also carries a significance claim. `scripts/verify.sh` asserts that exit code, then checks two runs write byte-identical `results.json`. `python3 -m evalvalidity --selftest` plants four defects (McNemar over all pairs, independent bootstrap resampling, n-gram size 1, no normalization before hashing) plus one clean control and prints `selftest 5/5`.

## How the checks are themselves checked

An eval gate is only useful if it can fail. Each row names a question a reviewer asks and the command that answers it.

| if you ask | then run | it prints |
|---|---|---|
| do the tests catch a real bug, or only pass? | `make mutants` | `mutants 15/15 caught` and `mutation score 15/15`: fifteen one-line bugs (listed in `scripts/mutants.py`) are planted one at a time, and each makes the tests fail |
| is the mutation run safe to repeat? | `make mutants` | mutants are planted in a temp copy of the repo; `git status --porcelain` and the source hashes are unchanged during and after the run (a test checks this) |
| does the test treat clustered items correctly? | `python3 -m pytest -q tests/test_stats.py tests/test_gate.py` | the planted `clustered` pair is significant per item and not per cluster; a pair with a real cluster-level gap stays `SIGNIFICANT`; identity clusters equal the paired bootstrap |
| do many comparisons produce false alarms? | `python3 -m evalvalidity --pairs data/pairs_many.json` | `SIGNIFICANT after Holm 0/20` while 2 of 20 null pairs are raw significant |
| is the significance test itself calibrated? | `python3 -m evalvalidity --calibrate` | false positives on 2000 null pairs per seed, 5 seeds, against a binomial bound; a one-tailed McNemar fails it |
| does the detector find what it claims to find? | `python3 -m evalvalidity --selftest` | `selftest 5/5`: four planted defects are each caught and one clean control passes |
| can the gate actually fail? | `bash scripts/verify.sh` | `GREEN`: the script asserts the shipped run exits 1 on the planted leaks and the underpowered claim |
| is the run reproducible? | `bash scripts/verify.sh` | the same script checks that two runs write byte-identical `results.json` |
| do the published numbers match the code? | `python3 -m pytest -q` | all tests pass: the tests fail if the tables above drift from the measured output |

These checks test the checks, not the world. The same author plants the bugs and leaks. A pass shows the suite catches these defects, not every defect. See Limitations.

## Limitations

- The data is synthetic. The same author wrote the detector and planted the leaks. "Planted recovered 10/10" shows the detector finds what its author built it to find, not what real leaks look like.
- The accuracy columns come from a generator with a shared per-item difficulty term plus noise. Real model errors may correlate differently. That changes the discordant rate and so the MDE.
- MDE uses a normal approximation with the observed discordant rate, so it is itself an estimate and is noisy at small n.
- The `UNDERPOWERED` rule is a winner's-curse guard. At small n, a result that reaches significance overstates the true gap (Type M error, Gelman and Carlin 2014), so the gate refuses the claim. It is not a post-hoc power calculation. `max_mde` (0.08) is a project choice, not a standard.
- One seed per pair. The `no_gap` pair is non-significant for this seed; a different seed would be significant about 5 percent of the time by design of the test.
- Contamination checks are lexical. Paraphrased leaks, translated leaks and leaks through a corpus you do not hold are invisible. Items shorter than 13 words have no 13-grams, so they get `TOO_SHORT`, not `CLEAN`. The run counts and reports them. The gate does not check them for partial overlap, and it counts each as a failure against `contaminated_floor`.
- MinHash is an estimate (about 0.035 standard error at Jaccard 0.8 with 128 permutations); items near the 0.7 threshold can flip with the seed.
- The tool assumes per-item correctness is independent unless you supply cluster ids. The cluster bootstrap needs them from you; the tool does not infer clusters. A pair with no cluster ids stops the run with `ERROR missing_cluster_ids` and exit 2 unless the pair carries `"independent": true` or you pass `--assume-independent`; results record `independence` per pair.
- This is a control template, not an operating control: no named owner, no signed evidence.
- Holm is conservative: it controls the chance of any false positive across the run and gives up power to do so.
- The calibration covers the null generator shipped here only (a shared per-item difficulty term plus noise), not the error structure of real models.
- The clustered pair and the 20 null pairs use seeds chosen to show a failure; they illustrate the checks and are not typical draws.
- Within-set duplicate detection is lexical, like the contamination checks.

## Reproduce

```
bash scripts/verify.sh
```

The repo needs Python 3.8+ and pytest. The script requires shellcheck. Optional: scipy. One test cross-checks the McNemar p-values against `scipy.stats.binomtest` and skips without scipy.
