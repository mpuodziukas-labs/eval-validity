# Changelog

## 2026-12-15

- Mutants run on a temp copy of the repo, so the real tree is never written.
- Cluster bootstrap CI, design effect, and the `NOT_SIGNIFICANT_CLUSTERED` verdict, with one planted clustered pair.
- `python3 -m evalvalidity --calibrate`: false positive count of the exact test on 2000 null pairs against a binomial bound; exit 1 above it.
- Holm correction across pairs: `p_holm` in results.json, and `--pairs` over 20 null pairs.
- `agreement` flag per pair (exact test decides, bootstrap interval is descriptive); UNDERPOWERED reworded as a winner's-curse guard.
- Clopper-Pearson one-sided bounds: false positive upper bound and recall lower bound in the contamination table.
- Within-set duplicates in the eval set: groups recovered and effective n (`data/eval_dupes.jsonl`).
