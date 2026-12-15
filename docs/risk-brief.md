# Risk brief

All data in this repo is synthetic and the leaks are planted by the author of the detector. Nothing here was measured on a real model or dataset.

## Limits: what it does not detect

- A paraphrased leak. The check is lexical, so an eval item that reworks a corpus passage word by word can pass as `CLEAN`. Reproduced below (false pass).
- A translated leak, or a leak through a corpus you do not hold.
- A clean item that shares a long standard passage with the corpus, such as a shared instruction text. It is flagged `OVERLAP` and fails the run. Reproduced below (false fail).
- Correlated items when no cluster ids are given. The tool does not infer clusters.
- Real model error structure. The calibration covers only the shipped null generator.
- Items shorter than 13 words have no 13-grams. They get `TOO_SHORT`, not `CLEAN`, and are not checked for partial overlap. The run fails only if more than `max_too_short_share` (0.1, printed by `python3 -m json.tool thresholds.json`) of the items are `TOO_SHORT`.

## What can go wrong

| risk | how the repo detects it | command |
|---|---|---|
| A significant claim from too few items | `UNDERPOWERED` when the MDE exceeds `max_mde` 0.08 | `python3 -m evalvalidity --out $TMPDIR/results.json` |
| Items from one source counted as independent | cluster bootstrap CI and design effect, `NOT_SIGNIFICANT_CLUSTERED` | same |
| Many comparisons, a few raw hits | Holm adjustment across pairs | `python3 -m evalvalidity --pairs data/pairs_many.json` |
| Eval items copied from the reference corpus | exact hash, 13-gram rate, MinHash near-duplicate | same gate run |
| Items too short to carry a 13-gram | `TOO_SHORT` verdict, counted, share capped by `max_too_short_share` | same gate run |
| Duplicate items inside the eval set | groups and an effective n | same gate run |
| The significance test itself is miscalibrated | false positive count on 2000 null pairs per seed, 5 seeds, each against a binomial bound | `python3 -m evalvalidity --calibrate` |

## Residual risk

- Paraphrase and translation leaks pass the contamination check.
- Boilerplate shared with the corpus fails clean items, so a failed run needs a human read of the flagged items.
- The thresholds (`max_mde` 0.08, `ngram_flag` 0.05, `jaccard_dup` 0.7) are project choices (`python3 -m json.tool thresholds.json` prints them). A different choice changes both error counts below.
- The calibration covers 5 seeds of one null generator. All five counts stay under the bound, which does not make the test valid for real model errors.
- One seed per pair. A null pair can still come out significant about 5 percent of the time by design of the test.

## Worked policy case

Policy: do not cite a pair whose MDE exceeds `max_mde`.

Case: the `small_n` pair claims significance with 30 items. Command:

```
python3 -m evalvalidity --out $TMPDIR/results.json --table
```

Relevant output:

```
| small_n | 30 | 0.6000 | 0.4333 | +0.1667 | [+0.0333, +0.3000] | 0.0625 | 0.2088 | UNDERPOWERED |
FAIL underpowered_claim: small_n (n=30, mde=0.2088)
gate exit 1
```

The MDE of 0.2088 is above 0.08, so the claim is refused whatever the p-value. The raw McNemar p is 0.0625 and the Holm p is 0.125. Action under the policy: do not cite `small_n`. Collect more items and rerun. `python3 -m evalvalidity --out $TMPDIR/results.json` prints the MDE and the p-values.

## False pass

Input: `examples/false_pass/`. Item `e000` is the corpus passage `c900` with every 8th word replaced. It is a leak by construction. No 13-gram survives and the MinHash Jaccard stays below 0.7, so the gate accepts it.

```
make false-pass
```

```
python3 scripts/cases.py false_pass
gate exit 0
e000 truth=leaked verdict=CLEAN ngram_rate=- max_jaccard=- -> FALSE PASS
e001 truth=clean verdict=CLEAN ngram_rate=- max_jaccard=-
```

The `-` marks an item the gate did not flag, so no rates are stored for it.

## False fail

Input: `examples/false_fail/`. Item `e000` is independently written except for one 20-word standard passage that the corpus documents also carry. It is not a leak. The 13-gram rate is 0.2, above `ngram_flag` 0.05, so the gate rejects it.

```
make false-fail
```

```
python3 scripts/cases.py false_fail
FAIL contamination: 1 items above floor 0
gate exit 1
e000 truth=clean verdict=OVERLAP ngram_rate=0.2 max_jaccard=0.164062 -> FALSE FAIL
e001 truth=clean verdict=CLEAN ngram_rate=- max_jaccard=-
```

Both commands exit 0 only while the misjudgment is reproduced. If the detector is later changed so that either case is judged correctly, the command exits 1 and tests/test_cases.py fails, which is the signal to update this brief.
