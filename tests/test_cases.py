import subprocess
import sys

ROOT = __file__.rsplit("/tests/", 1)[0]


def _run(case):
    return subprocess.run([sys.executable, "scripts/cases.py", case], cwd=ROOT,
                          capture_output=True, text=True)


def test_false_pass_is_reproduced():
    r = _run("false_pass")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "e000 truth=leaked verdict=CLEAN" in r.stdout and "-> FALSE PASS" in r.stdout
    assert "gate exit 0" in r.stdout


def test_false_fail_is_reproduced():
    r = _run("false_fail")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "e000 truth=clean verdict=OVERLAP" in r.stdout and "-> FALSE FAIL" in r.stdout
    assert "gate exit 1" in r.stdout
