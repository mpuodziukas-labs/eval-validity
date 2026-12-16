# Changelog

All notable changes to this project are listed here, newest first.

## 2026-12-16

- 2026-12-16 ci: actions pinned to full commit ids
- docs: first-screen if/then block, control map with OSCAL file, plainer README prose

### Fixed

- SPEC rows name their proving command first, so three label spans no longer run as commands.
- fix: gate fails on unchecked items and on pairs with no cluster ids. Any `TOO_SHORT` item counts against `contaminated_floor`. A pair with no cluster ids stops the run with `ERROR missing_cluster_ids` and exit 2 unless the pair carries `"independent": true` or the run passes `--assume-independent`. README limits line: a control template, not an operating control.

### Added

- docs: first screen shows the gate holding planted cases (README block regenerated, 8f3d8105).
- README first-screen block with the proof command, generated.
- `make false-pass` and `make false-fail`: one paraphrased leak the contamination check accepts and one clean item it rejects, with `tests/test_cases.py`.
- `docs/decision-memo.md`, `docs/risk-brief.md` and `docs/control-table.md`, with a "Read this as" block in the README.
- `docs/decisions/0001-exact-test-decides.md`, README Quickstart, Prior art and Failure modes sections, and a `selftest` make target.
- `--calibrate` runs 5 seeds and prints the count per seed plus min and max; any seed above the bound exits 1. New `TOO_SHORT` verdict for items under 13 words, with `max_too_short_share` 0.1 in `thresholds.json`. Three mutants for the new paths (15/15). The four prior-art citations were checked by web search; the 13-gram detail for the first one was confirmed through the paper's official repository, not the paper text.
- Docs: the risk brief limits heading now contains "Limits", the decision memo states the decision in its first sentence, and every threshold or count in the memo and brief sits beside a command that prints it.
- Docs: the decision memo states its three supporting arguments as headings under the decision, each with a command that prints its number.
- Docs: shorter sentences in the README, decision memo and risk brief. No number or command changed.

## 2026-12-15

### Added

- Cluster bootstrap CI, design effect, and the `NOT_SIGNIFICANT_CLUSTERED` verdict, with one planted clustered pair.
- Holm correction across pairs: `p_holm` in `results.json`, and `--pairs` over 20 null pairs.
- `python3 -m evalvalidity --calibrate`: false positive count of the exact test on 2000 null pairs against a binomial bound; exit 1 above it.
- `agreement` flag per pair: the exact test decides, the bootstrap interval is descriptive.
- Clopper-Pearson one-sided bounds on false positives and recall in the contamination table.
- Within-set duplicates in the eval set: groups recovered and effective n (`data/eval_dupes.jsonl`).
- Twelve mutants, one or more per feature; the run prints `mutation score N/N`.

### Changed

- The `UNDERPOWERED` rule is described as a winner's-curse guard.
- Limitations updated: clustered items are handled when cluster ids are supplied.

### Fixed

- Mutants run on a temp copy of the repo, so the real tree is never written.
