# Reproduce every number in the delivery

From a clean clone:

```bash
python -m pip install -r requirements.txt
python tools/build_tokens.py
python tools/build_figures.py
python tools/check_all.py
python tools/check_figma_evidence.py
python -m pytest -q
```

Expected tail of `check_all.py`:

```
check_ac1_tokens: exit=0 checks=13 pass=13 fail=0
check_ac2_dei: exit=0 checks=8 pass=8 fail=0
check_ac3_cvd: exit=0 checks=10 pass=10 fail=0
check_ac4_contrast: exit=0 checks=18 pass=18 fail=0
check_ac5_modes: exit=0 checks=18 pass=18 fail=0
TOTAL modules=5 failed_modules=0
```

`python tools/check_figma_evidence.py` validates the delivered `.fig`, the read-only Figma runtime
readback, the saved-`.fig` probe and both real 2560x1440 screenshots. On the delivered artifacts it
reports `ac5-figma-evidence: 139 lines, 0 failure(s)` and exits 0. Full detail: `design/figma/RUNBOOK.md`.

`python -m pytest -q` runs the same token criteria independently of the checker scripts (14 tests).

The build steps write only inside `tokens/`, `design/` and `docs/`; nothing talks to the network.
The screenshots are regenerated bit-for-bit from `design/palette-source.json`, so a review can
diff the images after changing a single colour.
