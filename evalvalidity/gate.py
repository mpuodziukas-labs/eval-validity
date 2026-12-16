"""Gate: exit 1 on contamination above the floor or a significance claim on an
UNDERPOWERED pair. Output is deterministic (no timestamps, no paths)."""
import argparse
import json
import os
import sys

from . import contam, stats

EXPECTED = {"exact": "DUPLICATE", "near": "DUPLICATE", "span": "OVERLAP"}


def _jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def run(data_dir, config_path, out_path, assume_independent=False):
    with open(config_path) as f:
        cfg = json.load(f)
    with open(os.path.join(data_dir, "pairs.json")) as f:
        pairs = json.load(f)["pairs"]
    items = _jsonl(os.path.join(data_dir, "eval.jsonl"))
    corpus = _jsonl(os.path.join(data_dir, "corpus.jsonl"))
    failures, prs = [], []
    for p, r in zip(pairs, stats.evaluate_pairs(pairs, cfg, assume_independent)):
        r["name"], r["claim_significant"] = p["name"], p["claim_significant"]
        prs.append(r)
        if r["claim_significant"] and r["verdict"] == "UNDERPOWERED":
            failures.append("underpowered_claim: %s (n=%d, mde=%.4f)" % (p["name"], r["n"], r["mde"]))
        if r["claim_significant"] and r["verdict"] == "NOT_SIGNIFICANT_CLUSTERED":
            failures.append("clustered_claim: %s (design effect %.2f, cluster CI [%+.4f, %+.4f] includes 0)"
                            % (p["name"], r["design_effect"], r["cl_lo"], r["cl_hi"]))
    recs = contam.classify_items(items, corpus, cfg)
    counts = {v: sum(r["verdict"] == v for r in recs) for v in ("CLEAN", "OVERLAP", "DUPLICATE", "TOO_SHORT")}
    planted = [(i, r) for i, r in zip(items, recs) if i["planted"] != "none"]
    ok = sum(r["verdict"] == EXPECTED[i["planted"]] for i, r in planted)
    clean = [r for i, r in zip(items, recs) if i["planted"] == "none"]
    fp = sum(r["verdict"] in ("OVERLAP", "DUPLICATE") for r in clean)
    bad = counts["OVERLAP"] + counts["DUPLICATE"]
    if bad > cfg["contaminated_floor"]:
        failures.append("contamination: %d items above floor %d" % (bad, cfg["contaminated_floor"]))
    if counts["TOO_SHORT"] > cfg["contaminated_floor"]:
        failures.append("unchecked: %d items too short to check, counted against floor %d"
                        % (counts["TOO_SHORT"], cfg["contaminated_floor"]))
    share = counts["TOO_SHORT"] / len(items) if items else 0.0
    if share > cfg["max_too_short_share"]:
        failures.append("too_short: %d/%d items (share %.2f) above max_too_short_share %.2f"
                        % (counts["TOO_SHORT"], len(items), share, cfg["max_too_short_share"]))
    dupes = None
    dpath = os.path.join(data_dir, "eval_dupes.jsonl")
    if os.path.exists(dpath):
        ditems = _jsonl(dpath)
        found = [sorted(g) for g in contam.within_set_duplicates(ditems, cfg)]
        want = {}
        for i in ditems:
            if i["planted"] != "none":
                want.setdefault(i["planted"], []).append(i["id"])
        hit = sum(sorted(v) in found for v in want.values())
        dupes = {"n": len(ditems), "effective_n": contam.effective_n(ditems, found),
                 "groups_recovered": "%d/%d" % (hit, len(want)), "extra_groups": len(found) - hit}
    res = {"label": "SYNTHETIC", "pairs": prs, "failures": failures, "exit": 1 if failures else 0, "eval_dupes": dupes,
           "contamination": {"counts": counts, "contaminated": bad,
                             "floor": cfg["contaminated_floor"], "n_items": len(items),
                             "planted_recovered": "%d/%d" % (ok, len(planted)),
                             "clean_false_positives": fp, "clean_n": len(clean),
                             "clean_fp_upper": stats.clopper_pearson_upper(fp, len(clean)),
                             "recall_lower": stats.clopper_pearson_lower(ok, len(planted)),
                             "flagged": [r for r in recs if r["verdict"] != "CLEAN"]}}
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w") as f:
        f.write(json.dumps(res, sort_keys=True, indent=2) + "\n")
    return res["exit"]


def run_pairs(pairs_path, cfg, assume_independent=False):
    """Pairs only (no contamination data): counts after Holm against raw p below alpha."""
    with open(pairs_path) as f:
        pairs = json.load(f)["pairs"]
    res = stats.evaluate_pairs(pairs, cfg, assume_independent)
    raw = [r for r in res if r["p_value"] < cfg["alpha"]]
    return {"n": len(res), "significant": sum(r["verdict"] == "SIGNIFICANT" for r in res),
            "raw_significant": len(raw),
            "raw_significant_ci_excludes_0": sum(r["ci_lo"] > 0 or r["ci_hi"] < 0 for r in raw)}


def pairs_line(s):
    return ("many pairs: SIGNIFICANT after Holm %d/%d, raw p below alpha %d/%d"
            % (s["significant"], s["n"], s["raw_significant"], s["n"]))


def table_lines(res):
    rows = ["| pair | n | acc A | acc B | diff | 95% CI | McNemar p | MDE | verdict |",
            "|---|---|---|---|---|---|---|---|---|"]
    for r in res["pairs"]:
        rows.append("| %s | %d | %.4f | %.4f | %+.4f | [%+.4f, %+.4f] | %.4g | %.4f | %s |" % (
            r["name"], r["n"], r["acc_a"], r["acc_b"], r["diff"], r["ci_lo"], r["ci_hi"],
            r["p_value"], r["mde"], r["verdict"]))
    rows += ["", "| pair | McNemar p | Holm p | CI excludes 0 | agreement |", "|---|---|---|---|---|"]
    for r in res["pairs"]:
        rows.append("| %s | %.4g | %.4g | %s | %s |" % (
            r["name"], r["p_value"], r["p_holm"], "yes" if r["ci_lo"] > 0 or r["ci_hi"] < 0 else "no",
            r["agreement"]))
    cl = [r for r in res["pairs"] if "design_effect" in r]
    if cl:
        rows += ["", "| clustered pair | item CI | cluster CI | design effect | verdict |",
                 "|---|---|---|---|---|"]
        for r in cl:
            rows.append("| %s | [%+.4f, %+.4f] | [%+.4f, %+.4f] | %.2f | %s |" % (
                r["name"], r["ci_lo"], r["ci_hi"], r["cl_lo"], r["cl_hi"],
                r["design_effect"], r["verdict"]))
    c = res["contamination"]
    rows += ["", "| eval items | CLEAN | OVERLAP | DUPLICATE | TOO_SHORT | planted recovered | clean false positives |",
             "|---|---|---|---|---|---|---|",
             "| %d | %d | %d | %d | %d | %s | %d |" % (
                 c["n_items"], c["counts"]["CLEAN"], c["counts"]["OVERLAP"],
                 c["counts"]["DUPLICATE"], c["counts"]["TOO_SHORT"], c["planted_recovered"], c["clean_false_positives"])]
    rows += ["", "| clean false positives | 95% upper bound | planted recovered | 95% lower bound on recall |",
             "|---|---|---|---|",
             "| %d/%d | %.1f%% | %s | %.1f%% |" % (
                 c["clean_false_positives"], c["clean_n"], 100 * c["clean_fp_upper"],
                 c["planted_recovered"], 100 * c["recall_lower"])]
    d = res.get("eval_dupes")
    if d:
        rows += ["", "eval_dupes: groups %s recovered, effective n %d/%d"
                 % (d["groups_recovered"], d["effective_n"], d["n"])]
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(prog="evalvalidity")
    ap.add_argument("--config", default="thresholds.json")
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results.json")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--assume-independent", action="store_true",
                    help="evaluate pairs that carry no cluster ids as independent items")
    ap.add_argument("--pairs", help="evaluate only this pairs file, with Holm across its pairs")
    args = ap.parse_args(argv)
    if args.selftest:
        from . import selftest
        return selftest.main()
    if args.calibrate:
        from . import calibrate
        with open(args.config) as f:
            return calibrate.main(json.load(f))
    if args.pairs:
        with open(args.config) as f:
            try:
                s = run_pairs(args.pairs, json.load(f), args.assume_independent)
            except stats.MissingClusterIds as e:
                print("ERROR " + str(e))
                return 2
        print(pairs_line(s))
        return 1 if s["significant"] else 0
    try:
        rc = run(args.data, args.config, args.out, args.assume_independent)
    except stats.MissingClusterIds as e:
        print("ERROR " + str(e))
        return 2
    with open(args.out) as f:
        res = json.load(f)
    if args.table:
        print("\n".join(table_lines(res)))
    for msg in res["failures"]:
        print("FAIL " + msg)
    print("gate exit %d" % rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
