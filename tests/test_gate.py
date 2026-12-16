import json
import os
import pathlib
import subprocess
import sys

from evalvalidity import gate, gen_data

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CFG = ROOT / "thresholds.json"


def run_gate(data, out):
    return gate.run(str(data), str(CFG), str(out))


def test_shipped_data_fails_gate_for_both_reasons(tmp_path):
    rc = run_gate(DATA, tmp_path / "r.json")
    res = json.loads((tmp_path / "r.json").read_text())
    assert rc == 1 and res["exit"] == 1
    kinds = {f.split(":")[0] for f in res["failures"]}
    assert kinds == {"contamination", "underpowered_claim", "clustered_claim"}
    verdicts = {p["name"]: p["verdict"] for p in res["pairs"]}
    assert verdicts == {"no_gap": "NOT_SIGNIFICANT", "real_gap": "SIGNIFICANT",
                        "small_n": "UNDERPOWERED", "clustered": "NOT_SIGNIFICANT_CLUSTERED"}
    assert res["contamination"]["planted_recovered"] == "10/10"
    assert res["contamination"]["clean_false_positives"] == 0


def test_clean_inputs_pass_gate(tmp_path):
    d = tmp_path / "clean"
    d.mkdir()
    (d / "corpus.jsonl").write_text((DATA / "corpus.jsonl").read_text())
    items = [json.loads(x) for x in (DATA / "eval.jsonl").read_text().splitlines()]
    keep = [i for i in items if i["planted"] == "none"]
    (d / "eval.jsonl").write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in keep))
    pairs = json.loads((DATA / "pairs.json").read_text())
    for p in pairs["pairs"]:
        p["claim_significant"] = p["name"] == "real_gap"
    (d / "pairs.json").write_text(json.dumps(pairs, sort_keys=True) + "\n")
    assert run_gate(d, tmp_path / "r.json") == 0


def test_results_are_byte_identical(tmp_path):
    run_gate(DATA, tmp_path / "a.json")
    run_gate(DATA, tmp_path / "b.json")
    assert (tmp_path / "a.json").read_bytes() == (tmp_path / "b.json").read_bytes()


def test_data_regenerates_identically(tmp_path):
    gen_data.main(str(tmp_path))
    for name in ("pairs.json", "eval.jsonl", "corpus.jsonl"):
        assert (tmp_path / name).read_bytes() == (DATA / name).read_bytes()


def test_all_data_labeled_synthetic():
    assert json.loads((DATA / "pairs.json").read_text())["label"] == "SYNTHETIC"
    for name in ("eval.jsonl", "corpus.jsonl"):
        lines = (DATA / name).read_text().splitlines()
        assert lines and all(json.loads(x)["label"] == "SYNTHETIC" for x in lines)


def test_readme_table_matches_measured(tmp_path):
    run_gate(DATA, tmp_path / "r.json")
    res = json.loads((tmp_path / "r.json").read_text())
    readme = (ROOT / "README.md").read_text()
    lines = gate.table_lines(res)
    assert len(lines) >= 8
    for line in lines:
        assert line in readme


def test_selftest_cli():
    p = subprocess.run([sys.executable, "-P", "-m", "evalvalidity", "--selftest"], cwd=ROOT, env=dict(os.environ, PYTHONPATH=str(ROOT)),
                       capture_output=True, text=True)
    assert p.returncode == 0
    assert p.stdout.strip().splitlines()[-1] == "selftest 5/5"


def test_planted_clustered_pair_shows_the_failure():
    from evalvalidity import stats
    cfg = json.loads(CFG.read_text())
    p = [x for x in json.loads((DATA / "pairs.json").read_text())["pairs"]
         if x["name"] == "clustered"][0]
    assert len(p["a"]) == 400 and len(set(p["clusters"])) == 40
    assert stats.mcnemar_exact(p["a"], p["b"]) < 0.05
    lo, hi = stats.paired_bootstrap_ci(p["a"], p["b"], cfg["seed"], cfg["bootstrap_resamples"])
    assert lo > 0 or hi < 0
    clo, chi = stats.cluster_bootstrap_ci(p["a"], p["b"], p["clusters"], cfg["seed"],
                                          cfg["bootstrap_resamples"])
    assert clo <= 0 <= chi


def test_gate_names_design_effect_on_clustered_claim(tmp_path):
    run_gate(DATA, tmp_path / "r.json")
    res = json.loads((tmp_path / "r.json").read_text())
    msgs = [f for f in res["failures"] if f.startswith("clustered_claim: clustered")]
    assert len(msgs) == 1 and "design effect" in msgs[0]
    v = {p["name"]: p for p in res["pairs"]}
    assert v["clustered"]["verdict"] == "NOT_SIGNIFICANT_CLUSTERED"
    assert v["real_gap"]["verdict"] == "SIGNIFICANT"


def test_clustered_seed_is_the_first_search_hit():
    cfg = json.loads(CFG.read_text())
    assert gen_data.find_clustered_seed(cfg) == gen_data.CLUSTERED_SEED


def test_main_run_carries_raw_and_holm_p(tmp_path):
    run_gate(DATA, tmp_path / "r.json")
    res = json.loads((tmp_path / "r.json").read_text())
    for r in res["pairs"]:
        assert r["p_holm"] >= r["p_value"]
    assert {p["name"]: p["verdict"] for p in res["pairs"]}["real_gap"] == "SIGNIFICANT"


def test_twenty_null_pairs_zero_significant_after_holm():
    cfg = json.loads(CFG.read_text())
    pairs = json.loads((DATA / "pairs_many.json").read_text())
    assert pairs["label"] == "SYNTHETIC" and len(pairs["pairs"]) == 20
    s = gate.run_pairs(str(DATA / "pairs_many.json"), cfg)
    assert s["n"] == 20 and s["significant"] == 0
    assert s["raw_significant"] >= 1
    assert s["raw_significant_ci_excludes_0"] >= 1


def test_pairs_cli_reports_counts():
    p = subprocess.run([sys.executable, "-P", "-m", "evalvalidity", "--pairs", "data/pairs_many.json"],
                       cwd=ROOT, env=dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1"),
                       capture_output=True, text=True)
    assert p.returncode == 0
    line = p.stdout.strip().splitlines()[-1]
    assert line.startswith("many pairs: SIGNIFICANT after Holm 0/20, raw p below alpha ")


def test_many_pairs_data_regenerates_identically(tmp_path):
    gen_data.main(str(tmp_path))
    assert (tmp_path / "pairs_many.json").read_bytes() == (DATA / "pairs_many.json").read_bytes()


def test_readme_many_pairs_line_matches_measured():
    cfg = json.loads(CFG.read_text())
    line = gate.pairs_line(gate.run_pairs(str(DATA / "pairs_many.json"), cfg))
    assert "`" + line + "`" in (ROOT / "README.md").read_text()


def test_agreement_small_n_disagrees_others_agree(tmp_path):
    run_gate(DATA, tmp_path / "r.json")
    res = json.loads((tmp_path / "r.json").read_text())
    ag = {p["name"]: p["agreement"] for p in res["pairs"]}
    assert ag["small_n"] == "DISAGREE"
    assert ag["real_gap"] == "AGREE" and ag["no_gap"] == "AGREE"
    small = [p for p in res["pairs"] if p["name"] == "small_n"][0]
    assert small["ci_lo"] > 0 and small["p_value"] > 0.05


def test_contamination_bounds_from_counts(tmp_path):
    run_gate(DATA, tmp_path / "r.json")
    c = json.loads((tmp_path / "r.json").read_text())["contamination"]
    assert c["clean_n"] == 50 and c["clean_false_positives"] == 0
    assert round(c["clean_fp_upper"], 4) == 0.0582
    assert round(c["recall_lower"], 3) == 0.741


def test_eval_dupes_three_groups_recovered(tmp_path):
    run_gate(DATA, tmp_path / "r.json")
    d = json.loads((tmp_path / "r.json").read_text())["eval_dupes"]
    assert d["groups_recovered"] == "3/3" and d["n"] == 40 and d["effective_n"] == 36
    assert d["extra_groups"] == 0


def test_eval_dupes_data_label_and_regen():
    rows = [json.loads(x) for x in (DATA / "eval_dupes.jsonl").read_text().splitlines()]
    assert len(rows) == 40 and all(r["label"] == "SYNTHETIC" for r in rows)
    assert {r["planted"] for r in rows} == {"none", "dup_a", "dup_b", "dup_c"}


def test_eval_dupes_regenerates_identically(tmp_path):
    gen_data.main(str(tmp_path))
    assert (tmp_path / "eval_dupes.jsonl").read_bytes() == (DATA / "eval_dupes.jsonl").read_bytes()


def test_existing_eval_set_has_no_within_set_duplicates():
    from evalvalidity import contam
    cfg = json.loads(CFG.read_text())
    items = [json.loads(x) for x in (DATA / "eval.jsonl").read_text().splitlines()]
    assert contam.within_set_duplicates(items, cfg) == []


def _short_dir(tmp_path, n_short, n_long=10):
    import json as _j
    long_ = lambda i: " ".join("w%d_%d" % (i, k) for k in range(30))
    corpus = [{"id": "c0", "text": " ".join("z%d" % k for k in range(30))}]
    items = [{"id": "s%d" % i, "planted": "none", "text": " ".join("z%d" % k for k in range(5, 13))}
             for i in range(n_short)]
    items += [{"id": "l%d" % i, "planted": "none", "text": long_(i)} for i in range(n_long)]
    (tmp_path / "corpus.jsonl").write_text("".join(_j.dumps(c) + "\n" for c in corpus))
    (tmp_path / "eval.jsonl").write_text("".join(_j.dumps(c) + "\n" for c in items))
    (tmp_path / "pairs.json").write_text(_j.dumps({"pairs": [
        {"name": "nc", "claim_significant": False, "independent": True,
         "a": [1, 0] * 20, "b": [1, 0] * 20}]}))
    return tmp_path


def test_too_short_share_above_max_fails_the_gate(tmp_path):
    import json as _j
    d = _short_dir(tmp_path, n_short=3)  # 3 of 13 items, planted 8-word leak
    out = tmp_path / "r.json"
    assert gate.run(str(d), str(ROOT / "thresholds.json"), str(out)) == 1
    res = _j.loads(out.read_text())
    assert res["contamination"]["counts"]["TOO_SHORT"] == 3
    assert res["contamination"]["counts"]["CLEAN"] == 10
    assert any(f.startswith("too_short:") for f in res["failures"])


def test_too_short_items_below_share_cap_still_fail_the_gate(tmp_path):
    import json as _j
    d = _short_dir(tmp_path, n_short=1, n_long=19)  # 1 of 20 = 0.05, under the share cap
    out = tmp_path / "r.json"
    assert gate.run(str(d), str(ROOT / "thresholds.json"), str(out)) == 1
    res = _j.loads(out.read_text())
    assert res["contamination"]["counts"]["TOO_SHORT"] == 1
    assert [f.split(":")[0] for f in res["failures"]] == ["unchecked"]
    assert "1 items too short to check" in res["failures"][0]


def test_no_too_short_items_no_unchecked_failure(tmp_path):
    import json as _j
    d = _short_dir(tmp_path, n_short=0, n_long=10)
    out = tmp_path / "r.json"
    assert gate.run(str(d), str(ROOT / "thresholds.json"), str(out)) == 0
    assert _j.loads(out.read_text())["failures"] == []


def _no_cluster_dir(tmp_path, marker):
    import json as _j
    d = _short_dir(tmp_path, n_short=0, n_long=10)
    pr = _j.loads((d / "pairs.json").read_text())
    for p in pr["pairs"]:
        p.pop("independent", None)
        if marker:
            p["independent"] = True
    (d / "pairs.json").write_text(_j.dumps(pr))
    return d


def test_missing_cluster_ids_stop_with_named_error(tmp_path, capsys):
    d = _no_cluster_dir(tmp_path, marker=False)
    rc = gate.main(["--data", str(d), "--out", str(tmp_path / "r.json"), "--config", str(CFG)])
    out = capsys.readouterr().out
    assert rc == 2
    assert "ERROR missing_cluster_ids: nc" in out
    assert not (tmp_path / "r.json").exists()


def test_assume_independent_flag_runs_and_says_so(tmp_path, capsys):
    d = _no_cluster_dir(tmp_path, marker=False)
    rc = gate.main(["--data", str(d), "--out", str(tmp_path / "r.json"), "--config", str(CFG),
                    "--assume-independent"])
    assert rc == 0
    res = json.loads((tmp_path / "r.json").read_text())
    assert res["pairs"][0]["independence"] == "assumed"


def test_pair_marked_independent_runs_without_flag(tmp_path):
    d = _no_cluster_dir(tmp_path, marker=True)
    rc = gate.main(["--data", str(d), "--out", str(tmp_path / "r.json"), "--config", str(CFG)])
    assert rc == 0


def test_pairs_cli_missing_cluster_ids_exits_nonzero(tmp_path):
    import json as _j
    f = tmp_path / "p.json"
    f.write_text(_j.dumps({"pairs": [{"name": "x", "claim_significant": False,
                                      "a": [1, 0] * 20, "b": [1, 0] * 20}]}))
    base = [sys.executable, "-P", "-m", "evalvalidity", "--pairs", str(f)]
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    p = subprocess.run(base, cwd=ROOT, env=env, capture_output=True, text=True)
    assert p.returncode == 2 and "ERROR missing_cluster_ids: x" in p.stdout
    q = subprocess.run(base + ["--assume-independent"], cwd=ROOT, env=env, capture_output=True, text=True)
    assert q.returncode == 0
