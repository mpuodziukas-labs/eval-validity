#!/usr/bin/env python3
# prevents: committed data or README tables drifting from what the code produces
"""Rebuild data/ from the fixed seeds, rerun the gate, and fail if a README table line is stale."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
from evalvalidity import gate, gen_data  # noqa: E402

gen_data.main("data")
rc = gate.run("data", "thresholds.json", "out/regen.json")
import json  # noqa: E402

res = json.load(open("out/regen.json"))
readme = open("README.md").read()
stale = [l for l in gate.table_lines(res) if l not in readme]
for l in stale:
    print("stale README line: " + l)
print("regen gate rc %d, %d stale README lines" % (rc, len(stale)))
sys.exit(1 if stale else 0)
