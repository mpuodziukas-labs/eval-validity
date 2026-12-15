import json
import os
import pathlib
import subprocess
import sys
import time

from evalvalidity import calibrate, stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "thresholds.json").read_text())


def test_binomial_quantile_known_values():
    assert calibrate.binom_quantile(400, 0.05, 0.975) == 29
    assert calibrate.binom_quantile(10, 0.5, 0.5) == 5
    assert calibrate.binom_quantile(5, 0.5, 1.0) == 5


def test_exact_mcnemar_is_calibrated_and_conservative():
    k, count, bound = calibrate.run(CFG)
    assert count == 2000 and bound == 120
    assert k <= bound
    assert k < 0.05 * count


def test_one_tailed_mcnemar_fails_calibration():
    def one_tailed(a, b):
        return stats.mcnemar_exact(a, b) / 2

    k, count, bound = calibrate.run(CFG, mcnemar=one_tailed)
    assert k > bound


def test_calibrate_cli_passes_fast():
    t = time.time()
    p = subprocess.run([sys.executable, "-P", "-m", "evalvalidity", "--calibrate"], cwd=ROOT,
                       env=dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1"),
                       capture_output=True, text=True)
    assert p.returncode == 0
    assert time.time() - t < 20
    lines = p.stdout.strip().splitlines()
    assert len([l for l in lines if l.startswith("calibration seed ")]) == 5
    line = lines[-1]
    assert line.startswith("calibration: false positives min ") and " max " in line
    assert "of 2000 per seed over 5 seeds at alpha 0.05" in line
    assert line.endswith("PASS")


def test_seed_spread_has_five_distinct_seeds_and_first_matches_single_run():
    ks, count, bound = calibrate.run_seeds(CFG)
    assert len(ks) == 5 and count == 2000 and bound == 120
    assert ks[0] == calibrate.run(CFG)[0]
    assert len(set(ks)) > 1
    assert all(k <= bound for k in ks)


def test_one_bad_seed_makes_the_run_exit_1(capsys):
    calls = [0]

    def bad_third_seed(a, b):
        calls[0] += 1
        return 0.0 if (calls[0] - 1) // calibrate.COUNT == 2 else 1.0

    assert calibrate.main(CFG, mcnemar=bad_third_seed) == 1
    out = capsys.readouterr().out
    assert "calibration seed 2: false positives 2000/2000" in out
    assert "seed 0: false positives 0/2000" in out
    assert out.strip().splitlines()[-1].endswith("FAIL")


def test_readme_calibration_line_matches_measured():
    assert "`" + calibrate.line(CFG) + "`" in (ROOT / "README.md").read_text()
