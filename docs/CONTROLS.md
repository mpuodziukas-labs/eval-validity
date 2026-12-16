# Controls

This is a control template, not an operating control. Each row names a NIST control this repo supports and the command that shows it. "Supports" means the repo is evidence toward the control. It does not mean that any system has put the control in place or that the control works there.

<!-- controls:begin sha=c01c66c2 -->
| framework | control | control title | what this repo does | proving command |
|---|---|---|---|---|
| NIST AI RMF 1.0 | MEASURE 2.5 | AI systems evaluated for trustworthy characteristics | Holds an eval claim whose sample is too small or whose items cluster | `python3 -m pytest -q tests/test_stats.py tests/test_gate.py` |
| NIST AI RMF 1.0 | MEASURE 2.1 | AI systems evaluated for trustworthy characteristics | Flags planted exact, near-duplicate and span leaks between test and training items | `python3 -m pytest -q tests/test_contam.py` |
| NIST AI RMF 1.0 | MEASURE 4.2 | Feedback about measurement efficacy | Counts the significance test's own false positives on null pairs over 5 seeds | `python3 -m evalvalidity --calibrate` |
| NIST SP 800-53 Rev 5 | SA-11 | Developer Testing and Evaluation | Tells four planted defects from one clean control in its selftest | `python3 -m evalvalidity --selftest` |
| NIST AI 600-1 | GAI: Confabulation | Confabulation | Holds a score claim the data cannot support before it is reported | `python3 -m pytest -q tests/test_stats.py tests/test_gate.py` |
<!-- controls:end -->

The OSCAL file [controls/assessment-results.json](controls/assessment-results.json) also holds the 4 SP 800-53 and AI RMF rows. The receipts-to-oscal tool wrote it in OSCAL 1.1.x from one run of each command. It leaves out the CSF 2.0, SSDF and AI 600-1 rows, because the tool reads only SP 800-53 and AI RMF ids. A script writes this page. To change it, edit the row source and rebuild.
