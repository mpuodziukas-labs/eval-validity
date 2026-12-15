PY ?= python3

.PHONY: test mutants regen

test:
	$(PY) -m pytest -q

mutants:
	$(PY) scripts/mutants.py

regen:
	PYTHONDONTWRITEBYTECODE=1 $(PY) scripts/regen.py
