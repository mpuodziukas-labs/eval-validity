# 0001: the exact McNemar test decides, the bootstrap CI describes

## Context

Each pair gets two answers about the accuracy difference: an exact McNemar p-value (binomial on the discordant pairs) and a seeded paired bootstrap CI (10000 resamples). They can disagree. In the shipped data the `small_n` pair has n=30, McNemar p 0.0625 and a 95% CI of [+0.0333, +0.3000]. The CI excludes 0 and p is above alpha 0.05. The README table marks it `DISAGREE`.

## Choice

The exact test decides the verdict (`SIGNIFICANT` needs p below `alpha`, Holm-adjusted across pairs). The bootstrap CI is reported and compared through the `agreement` field (`AGREE` or `DISAGREE`). It does not change the verdict by itself. The one exception is the cluster bootstrap CI, which is also required to exclude 0 when the caller supplies `clusters`.

## Option turned down

Let the item-level bootstrap CI decide, or require both to agree before reporting a verdict. The CI is a resampling estimate and depends on the seed and the resample count. The exact test is a closed-form count on the discordant pairs, so it has one answer per input. A CI-only rule would call `small_n` significant at n=30.

## Cost

A CI that excludes 0 can sit next to a `NOT_SIGNIFICANT` or `UNDERPOWERED` verdict, and a reader has to look at `agreement` to see why. The exact test is also conservative: on 2000 null pairs it gave 63 false positives at alpha 0.05 (`python3 -m evalvalidity --calibrate`), below the nominal 100.
