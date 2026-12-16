# Decision memo: may this eval result be cited?

All data in this repo is synthetic. This memo describes what the gate does on that data. It does not describe a real deployment.

## Decision

Cite a paired accuracy comparison (model A vs model B) and its eval set only if the gate exits 0. Hold it if any check fails. The gate answers per run: exit 0 means no check fired, exit 1 means at least one did. Exit 0 is the minimum for citing, not proof that the result is true.

### Too few items cannot support a claim

The `small_n` pair claims significance with 30 items, but its minimum detectable effect is above `max_mde` 0.08, so the gate refuses it whatever the p-value.
`python3 -m evalvalidity --out $TMPDIR/results.json` prints `FAIL underpowered_claim: small_n (n=30, mde=0.2088)`.

### One copied item is enough to hold the set

`contaminated_floor` is 0, so a single `OVERLAP` or `DUPLICATE` item fails the run. The fix is to remove the flagged items and rerun.
`python3 -m evalvalidity --out $TMPDIR/results.json` prints `FAIL contamination: 10 items above floor 0`.

### Exit 0 misses paraphrased leaks, so it is only the minimum

The contamination check is lexical. A reworded leak passes, and a clean item that shares a standard passage with the corpus fails, as [the risk brief](risk-brief.md) reproduces.
`make false-pass` prints `gate exit 0` and `FALSE PASS`; `make false-fail` prints `gate exit 1` and `FALSE FAIL`.

## Owner role

The role that publishes eval claims (called the eval owner here). The repo does not name a person and does not enforce who holds the role.

## Threshold

All values are in `thresholds.json`.

| check | threshold | command that prints it |
|---|---|---|
| significance | exact McNemar p below `alpha` 0.05, Holm-adjusted across the pairs in the run | | `python3 -m json.tool thresholds.json` |
| power | `UNDERPOWERED` when the minimum detectable effect exceeds `max_mde` 0.08 | | `python3 -m json.tool thresholds.json` |
| clusters | `NOT_SIGNIFICANT_CLUSTERED` when cluster ids are supplied and the cluster bootstrap CI includes 0 | | `python3 -m json.tool thresholds.json` |
| contamination | `contaminated_floor` 0: any eval item that is `OVERLAP` (13-gram rate at or above 0.05) or `DUPLICATE` (exact hash, or MinHash Jaccard at or above 0.7) fails the run | | `python3 -m json.tool thresholds.json` |
| short items | `max_too_short_share` 0.1: an item under 13 words gets `TOO_SHORT`; the run fails on any `TOO_SHORT` item, because it counts against `contaminated_floor`, and on a share above this cap | | `python3 -m json.tool thresholds.json` |
| calibration | `--calibrate` runs 5 seeds of 2000 null pairs and fails if any seed is above the binomial bound (120) | | `python3 -m evalvalidity --calibrate` |

## Action on breach

A `TOO_SHORT` item blocks: the gate counts it as a failure against `contaminated_floor`. Such an item has no 13-gram, so its overlap rate of 0 says nothing about leakage. The gate counts and prints it instead of reading it as `CLEAN`, and fails on it instead of passing it unchecked. The share cap remains as a second bound. The 0.1 cap (`python3 -m json.tool thresholds.json` prints it) is a project choice, not a standard.

The repo's action is mechanical: the gate prints one `FAIL` line per breach and exits 1. This memo adds a rule. The rule is a policy, not something the repo enforces. Do not cite the pair or the eval set until a rerun exits 0. To clear a breach, remove the flagged items or collect more items, then rerun.

## Evidence command

```
python3 -m evalvalidity --out $TMPDIR/results.json
```

On the shipped synthetic data it exits 1 on purpose. Last lines of its output:

```
FAIL underpowered_claim: small_n (n=30, mde=0.2088)
FAIL clustered_claim: clustered (design effect 2.18, cluster CI [-0.0025, +0.0900] includes 0)
FAIL contamination: 10 items above floor 0
gate exit 1
```

`bash scripts/verify.sh` asserts that exit code and prints `GREEN`.

## Limits

- The author of the detector planted the leaks. Recovering all planted leaks (`python3 -m evalvalidity --out $TMPDIR/results.json` prints `10 items above floor 0`) shows the detector finds what its author built it to find.
- Contamination checks are lexical. A paraphrased leak passes (reproduced in `docs/risk-brief.md`). Shared boilerplate can fail a clean item (also reproduced there).
- An item shorter than `ngram_n` (`python3 -m json.tool thresholds.json`) is not checked for partial overlap. An exact or near copy of a corpus text is still `DUPLICATE`; a short item embedded in a longer corpus text is `TOO_SHORT`.
- The tool treats items as independent unless the caller supplies cluster ids. The tool does not infer them.
- `max_mde` is a project choice, not a standard.
- Scope is paired binary accuracy and lexical leakage. The gate checks nothing else.
