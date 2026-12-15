import hashlib
import importlib.util
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_runner():
    spec = importlib.util.spec_from_file_location("mutants_runner", ROOT / "scripts" / "mutants.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def porcelain():
    return subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True).stdout


def sha(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def test_mutant_runs_on_a_copy_never_in_place():
    m = load_runner()
    rel, old, new = m.MUTANTS[0]
    before_status, before_sha = porcelain(), sha(rel)
    seen = {}

    def hook(copy_root):
        seen["real_sha"] = sha(rel)
        seen["copy"] = pathlib.Path(copy_root)
        seen["copy_text"] = (pathlib.Path(copy_root) / rel).read_text()

    caught = m.run_one(rel, old, new, hook=hook, pytest_args=["tests/test_stats.py"])
    assert caught is True
    assert seen["real_sha"] == before_sha
    assert new in seen["copy_text"] and old not in seen["copy_text"]
    assert seen["copy"].resolve() != ROOT
    assert not seen["copy"].exists()
    assert porcelain() == before_status and sha(rel) == before_sha


def test_readme_mutation_score_matches_listed_mutants():
    m = load_runner()
    n = len(m.MUTANTS)
    assert n >= 12
    readme = (ROOT / "README.md").read_text()
    assert "`mutants %d/%d caught`" % (n, n) in readme
    assert "`mutation score %d/%d`" % (n, n) in readme
