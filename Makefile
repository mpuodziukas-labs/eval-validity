PY ?= python3

.PHONY: test mutants selftest regen false-pass false-fail

test:
	$(PY) -m pytest -q

mutants:
	$(PY) scripts/mutants.py

selftest:
	$(PY) -m evalvalidity --selftest
	$(PY) scripts/mutants.py

regen:
	PYTHONDONTWRITEBYTECODE=1 $(PY) scripts/regen.py

false-pass:
	$(PY) scripts/cases.py false_pass

false-fail:
	$(PY) scripts/cases.py false_fail
