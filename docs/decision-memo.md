# Decision memo: may this eval result be cited?

All data in this repo is synthetic. This memo describes what the gate does on that data. It does not describe a real deployment.

## Decision

Whether a paired accuracy comparison (model A vs model B) and its eval set may be cited. The gate answers per run: exit 0 means no check fired, exit 1 means at least one did. Exit 0 is the minimum for citing, not proof that the result is true.

## Owner role

The role that publishes eval claims (called the eval owner here). The repo does not name a person and does not enforce who holds the role.

## Threshold

All values are in `thresholds.json`.

| check | threshold |
|---|---|
| significance | exact McNemar p below `alpha` 0.05, Holm-adjusted across the pairs in the run |
| power | `UNDERPOWERED` when the minimum detectable effect exceeds `max_mde` 0.08 |
| clusters | `NOT_SIGNIFICANT_CLUSTERED` when cluster ids are supplied and the cluster bootstrap CI includes 0 |
| contamination | `contaminated_floor` 0: any eval item that is `OVERLAP` (13-gram rate at or above 0.05) or `DUPLICATE` (exact hash, or MinHash Jaccard at or above 0.7) fails the run |

## Action on breach

The repo's action is mechanical: the gate prints one `FAIL` line per breach and exits 1. The rule this memo adds is a policy, not something the repo enforces: do not cite the pair or the eval set until a rerun exits 0. To clear a breach, remove the flagged items or collect more items, then rerun.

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

- The leaks are planted by the author of the detector. Recovering 10 of 10 planted leaks shows the detector finds what it was built to find.
- Contamination checks are lexical. A paraphrased leak passes (reproduced in `docs/risk-brief.md`). Shared boilerplate can fail a clean item (also reproduced there).
- Items are treated as independent unless the caller supplies cluster ids. The tool does not infer them.
- `max_mde` is a project choice, not a standard.
- Scope is paired 0/1 accuracy and lexical leakage. Nothing else is checked.
