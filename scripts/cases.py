"""Run the gate on examples/<case> and print each item's truth against the verdict.
Exit 0 only if the documented misjudgment is reproduced (false_pass or false_fail)."""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WANT = {"false_pass": ("leaked", "CLEAN", "FALSE PASS"),
        "false_fail": ("clean", "OVERLAP", "FALSE FAIL")}


def main(case):
    truth_w, verdict_w, label = WANT[case]
    data = os.path.join(ROOT, "examples", case)
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "r.json")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run([sys.executable, "-m", "evalvalidity", "--data", data, "--out", out],
                           cwd=ROOT, capture_output=True, text=True, env=env)
        sys.stdout.write(p.stdout)
        flagged = {r["id"]: r for r in json.load(open(out))["contamination"]["flagged"]}
    hit = False
    with open(os.path.join(data, "eval.jsonl")) as f:
        for line in f:
            item = json.loads(line)
            r = flagged.get(item["id"], {})
            verdict = r.get("verdict", "CLEAN")
            tag = ""
            if item["truth"] == truth_w and verdict == verdict_w:
                tag, hit = " -> " + label, True
            print("%s truth=%s verdict=%s ngram_rate=%s max_jaccard=%s%s" % (
                item["id"], item["truth"], verdict, r.get("ngram_rate", "-"), r.get("max_jaccard", "-"), tag))
    return 0 if hit else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
