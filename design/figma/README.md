# Figma source: Brand color variables and page 06

This folder contains the final Figma deliverable for order 2713: a native `.fig` source saved by
Figma Desktop 126.12.8 (Windows zh-CN), its read-only verification evidence, and the editable
colour sources used to build and cross-check it.

## Delivered files

| Path | Bytes | SHA-256 | What it is |
| --- | ---: | --- | --- |
| `2713-dataviz-tokens.fig` | 111446 | `428e9fb2d805d2a4441bfd5757ca4b9be923a7658fd6e9a4cdedb99f9708e03b` | Final `.fig` exported by Figma Desktop with File > Save local copy. ZIP members: `canvas.fig`, `thumbnail.png`, `meta.json`, `images/`. `meta.json`: `file_name=clean-candidate-2713`, `exported_at=2026-12-19T14:52:35.945Z`. |
| `run/figma-runtime-verify.json` | 6110 | `3e48cb1d10796d4af86e0d1866f36b8618e97e872e6cd8298779b11857ebec4a` | Verbatim read-only Figma Plugin API readback from the imported document (`generatedAt=2026-12-19T14:59:40.423Z`). |
| `run/saved-fig-probe.json` | 59934 | `df7bd695f7da3f26711e952f3e51e96aab7646751e829730fd9e4dcfa229d980` | Read-only OpenPencil CLI 0.18.0 parse of the Figma-saved `.fig` after export. |
| `run/evidence-manifest.json` | - | - | Schema v2 manifest with roles, bytes and SHA-256 values used by `tools/check_figma_evidence.py`. |
| `../screenshots/figma-variables-modes.png` | 290650 | `3580f3dec4ab12398e24bda528b67d62cb94ae81074dc172dedd7a3dd1abcdea` | Unedited 2560x1440 capture of the Figma Variables panel. |
| `../screenshots/figma-page06-overview-both-modes.png` | 414206 | `6053a2e4f3ccb21f394d827d82d67989b6c01246226565ce242d793f26fcaf23` | Unedited 2560x1440 capture of page 06 showing both frames at 40%. |

The screenshots are real Figma window captures; the hash-pinned originals live in
`delivery/work/2713/figma-live/` outside the repository. This folder only ships the final
Figma-saved `.fig` and its verification evidence.

## What is in the .fig

* **One page:** `06 图表与深色模式`, 398 nodes in total.
* **Variables:** one collection `Brand color`, modes `light` (default) and `dark`, 104 COLOR variables.
  Names are slash-grouped like the token paths: `color/brand/1`-`10`, `color/success/warning/error/info/1`-`10`,
  `color/gray/1`-`14`, `color/chart/categorical/1`-`8`, `color/chart/sequential/1`-`7`,
  `color/chart/diverging/1`-`9`, plus the 15 `color/bg/*`, `color/text/*`, `color/border/*`,
  `color/chart/*` surface/text/chart keys. Every variable has both mode values.
* **Two frames, 1280x1720 each:** `06 图表与深色模式 · Light` at (0, 0) and `06 图表与深色模式 · Dark`
  at (1380, 0). Per frame: 199 nodes including the frame = FRAME 1 + TEXT 104 + RECTANGLE 62 +
  ELLIPSE 18 + VECTOR 14. Text is native Noto Sans SC text (editable, 104 layers per frame).
* **Modes:** each frame explicitly sets the collection to `light` or `dark`; the read-only Figma
  readback reports explicit mode id == resolved mode id for each frame, and the saved-.fig probe
  confirms the same after Figma re-saved the file.
* **Variable bindings:** 258 solid paints per frame are bound to variables (516 total), using 48
  distinct variables per frame; there are 0 unbound solid paints. Background, cards, bars, lines,
  points, colour chips, sequential/diverging/brand ramps, text, axes, grids, labels and tooltips
  all reference `Brand color` variables.

Representative values (read back from Figma, decimal RGB 0-255, alpha 1):

| Variable | light | dark |
| --- | --- | --- |
| `color/bg/page` | 246, 247, 249 (`#F6F7F9`) | 12, 15, 21 (`#0C0F15`) |
| `color/brand/6` | 47, 91, 212 (`#2F5BD4`) | 109, 139, 240 (`#6D8BF0`) |
| `color/text/1` | 18, 22, 29 (`#12161D`) | 244, 246, 249 (`#F4F6F9`) |
| `color/chart/categorical/1` | 40, 94, 166 (`#285EA6`) | 97, 133, 211 (`#6185D3`) |

## Open and inspect

1. In Figma Desktop choose File > Open / import local `.fig` and select `2713-dataviz-tokens.fig`.
   The Pages panel shows `06 图表与深色模式` with the Light and Dark frames; zoom to 40% to see both.
2. Open the Variables panel (local variables) and expand `Brand color`: 104 variables and the
   `light` / `dark` columns are shown with different values for both modes.
3. Select either frame: its layer list has 198 child layers named `[NN] ...` in SVG paint order.
   Selecting a filled layer shows its colour bound to a `Brand color` variable.

## Verify in a clean clone

```bash
python -m pip install -r requirements.txt
python tools/check_all.py              # token/palette acceptance, 67 checks, 5 modules
python tools/check_figma_evidence.py   # Figma source + read-only runtime + saved-fig probe + PNGs
python -m pytest -q                    # token criteria
```

`tools/check_figma_evidence.py` is self-contained (Python + Pillow) and exits 0 only after 139 checks
pass. It validates the manifest, pinned hashes and bytes; the `.fig` ZIP members, CRC, Kiwi canvas and
metadata; the read-only runtime readback (collection/modes/104 variables/sample RGBA values/two frames/
explicit and resolved modes/element counts/258 bound paints per frame/0 unbound/48 distinct variables/
exact binding histograms); the saved-.fig probe (one page, one collection, 104 names, all 208 persisted
mode values, frames, bindings and 104 text layers per frame versus the SVGs); and both 2560x1440 PNGs
(dimensions, format, non-blank, expected light/dark background and brand colour pixels, left/right
luminance split).

Optional live re-parse of the delivered `.fig` with OpenPencil CLI 0.18.0:

```bash
# point to the CLI entry file in your OpenPencil installation; node must be on PATH
OPENPENCIL_CLI_JS=/path/to/@open-pencil/cli/bin/openpencil.js python tools/check_figma_evidence.py
```

With it set, the checker runs `openpencil eval 2713-dataviz-tokens.fig --stdin --json <
tools/probe_saved_fig.js` and requires the live output to equal the checked-in probe JSON.
Without the CLI the checker still validates the checked-in read-only probe and all other evidence.

## Re-run the read-only Figma runtime verifier

`tools/figma_runtime_verifier/` is the read-only Figma development plugin used to produce
`run/figma-runtime-verify.json`. It only calls read APIs: `getLocalVariableCollectionsAsync()`,
`getLocalVariablesAsync('COLOR')`, `figma.currentPage`, node `fills`/`strokes`, explicit/resolved
variable modes and `findAll`. It writes no document changes; it displays the JSON in an `800x760`
panel for copying (`figma.showUI` + `figma.notify`).

1. Open the delivered `.fig` in Figma Desktop.
2. Import `tools/figma_runtime_verifier/manifest.json` via Plugins > Development > Import plugin from
   manifest, then run `ClawForge 2713 ReadOnly Runtime Verifier`.
3. Copy the JSON from the panel into `design/figma/run/figma-runtime-verify.json` (replace the
   `generatedAt` / node ids with those of your run) and adapt the pinned expectations if you intentionally
   re-capture evidence; otherwise the shipped report already proves the delivered file.

## Authoring and provenance

* The `.fig` content was authored with OpenPencil CLI 0.18.0 from the same model (collection/modes/104
  variables from `variables.figma.json` and the two page-06 SVG layers). The authored file was then
  imported into Figma Desktop 126.12.8 and exported as the delivered `.fig` with File > Save local copy.
  The read-only runtime readback was captured afterwards from the imported Figma document.
* `variables.figma.json` remains the descriptor source of truth (collection, modes, 104 names, raw RGBA
  per mode); `tokens/tokens.json` is the W3C token export and is cross-checked by `tools/check_ac5_modes.py`.
* The page-06 SVGs (`page-06-chart-light.svg`, `page-06-chart-dark.svg`) are the editable vector models
  of the two frames (104 native `<text>` layers each); `tools/check_figma_evidence.py` recomputes the
  expected variable-binding histogram for each frame from them and from the descriptor.

## Notes on the legacy SVG/descriptor files

`variables.figma.json` uses the Figma variables API shape: channels are 0-1 floats; `valuesByMode[light|dark]`
holds `{r,g,b}` (alpha defaults to 1). `tools/check_ac5_modes.py` converts them to hex and compares all
208 values with `tokens.json`. The SVG pages are kept as readable, diffable models of page 06; they are
not the Figma deliverable itself.
