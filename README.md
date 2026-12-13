# clawhunt-2713-dataviz-tokens

A colour token set for data visualisation: two full modes (light and dark), eight categorical
series that stay distinguishable for deuteranopes and protanopes, sequential and diverging chart
ramps, and semantic plus neutral families for product surfaces. Every number quoted below is
produced by a script in this repository, so the palette can be re-measured rather than trusted.

```
tokens/            generated token set (JSON, strict per-mode JSON, CSS, TypeScript)
design/            editable palette source + colour swatch sheet + Figma-importable files
tools/             builders and acceptance checkers (Python 3.11, standard library only + Pillow)
tests/             pytest suite that re-asserts the acceptance criteria
docs/checks/       measured tables written by the checkers
docs/screenshots/  deuteranopia / protanopia simulation images + manifest
```

## Reproduce

```bash
python -m pip install -r requirements.txt
python tools/build_tokens.py     # palette source -> tokens/*, design/figma/variables.figma.json
python tools/build_figures.py    # -> design/figma/page-06-*.svg, design/palette-*.svg, docs/screenshots/*.png
python tools/check_all.py        # every acceptance checker, writes docs/checks/summary.log
python -m pytest -q              # same criteria as tests
```

Neither build step needs the network, a database or a Figma account. `python tools/check_all.py`
exits 0 only when all five acceptance groups pass; it currently reports:

```
check_ac1_tokens: exit=0 checks=13 pass=13 fail=0
check_ac2_dei:    exit=0 checks=8  pass=8  fail=0
check_ac3_cvd:    exit=0 checks=10 pass=10 fail=0
check_ac4_contrast: exit=0 checks=18 pass=18 fail=0
check_ac5_modes:  exit=0 checks=18 pass=18 fail=0
```

## Token families

`tokens/tokens.json` is one DTCG group named `color` with 104 tokens, each carrying both modes:

| family | keys | use |
| --- | --- | --- |
| `color.brand.1-10` | 10 | brand ramp, step 6 is the primary action colour |
| `color.success/warning/error/info.1-10` | 40 | feedback ramps, step 6 is the base |
| `color.gray.1-14` | 14 | neutral surfaces, borders and text, step 8 is the base |
| `color.chart.categorical.1-8` | 8 | series colours for bar/line/pie charts |
| `color.chart.sequential.1-7` | 7 | ordered magnitudes, low to high |
| `color.chart.diverging.1-9` | 9 | signed values around a neutral midpoint at step 5 |
| `color.bg/text/border/chart.*` | 15 | page, container, elevated, subtle surfaces; four text ranks; borders; axis, grid, label, tooltip |

```json
"color": {
  "$type": "color",
  "brand": {
    "6": { "$value": { "light": "#2F5BD4", "dark": "#6D8BF0" } }
  }
}
```

`tokens/tokens.light.json` and `tokens/tokens.dark.json` repeat the same 104 keys with a plain
string `$value`, for tools that want a single-mode file. `tokens/tokens.css` exposes
`--color-brand-6` style custom properties under `:root`, `[data-theme="dark"]` and a
`prefers-color-scheme: dark` block; `tokens/tokens.ts` exports the same map plus a
`token(name, mode)` helper. `docs/tokens-keys.md` lists every key with both values.

## How the palette was chosen

**Categorical.** Eight series must survive three viewing conditions: normal colour vision,
deuteranopia and protanopia. The set is built on two lightness tiers (four mid-dark, four light)
crossed with four blue-yellow positions, then tuned until all 28 pairs - not only neighbours -
clear a CIEDE2000 distance of 10 after simulation. A first hand-picked palette failed badly
(all-pairs minimum 1.15 under protanopia, series 1 and 6 collapsed); an Okabe-Ito style set
cleared the distance test but its black swatch disappeared on the dark page, so the final set
uses a mid-dark tier instead of black. Light mode: `#285EA6 #007578 #6C6C56 #A64017 #619DED
#4EB5B3 #D17873 #B39A35`. Dark mode lifts the same hues: `#6185D3 #009C9F #998F86 #CA5A32
#91C8FF #82DBD6 #FD9D8C #FADB6F`.

**Sequential.** One hue family, seven steps, monotonically decreasing lightness in light mode
and increasing in dark mode, so ordered data reads in the same direction in both themes.

**Diverging.** Nine steps, blue to red through a near-neutral fifth step (chroma below 6), which
keeps "no change" visually quiet instead of tinting it.

**Brand and semantic families.** Ramps are interpolated in CIELAB between three anchors per
family (tint, base, shade) with the base step pinned exactly to the agreed brand value, so the
scale stays perceptually even rather than sRGB-linear.

## Acceptance criteria and evidence

| criterion | artifact | check | measured |
| --- | --- | --- | --- |
| 1. token file parses and contains all agreed keys | `tokens/tokens.json` | `tools/check_ac1_tokens.py` | 104/104 keys, JSON + duplicate-key checks, both modes |
| 2. adjacent categorical CIEDE2000 >= 10 | `docs/checks/ac2-dei.md` | `tools/check_ac2_dei.py` | light min 21.86 (wrap 8-1: 56.99), dark min 21.37, 7/7 adjacent pairs each |
| 3. two CVD screenshots, all eight colours visible | `docs/screenshots/cvd-deuteranopia.png`, `cvd-protanopia.png` | `tools/check_ac3_cvd.py` | 8/8 colours >= 250 sampled pixels in both; min adjacent after simulation 11.72 (deutan) and 14.62 (protan) |
| 4. dark body-text contrast >= 4.5:1 everywhere | `docs/checks/ac4-contrast.md` | `tools/check_ac4_contrast.py` | dark worst 4.96 over 16 combinations, light worst 4.64; axis/border >= 3.0 for graphics |
| 5. colour variable collection has light and dark modes | `design/figma/variables.figma.json` | `tools/check_ac5_modes.py` | 1 collection, modes `["light","dark"]`, 104 variables x 2 values matching the token file |

Contrast follows WCAG 2.2 relative luminance; colour distance follows CIEDE2000 with the
Sharma (2005) parametric weights, validated against the published test pairs in `tools/colorlib.py`.
Simulation uses the Machado, Oliveira and Fernandes (2009) matrices at severity 1.0, applied in
linear RGB.

## The page-06 mock and Figma

AC5 asks for a Figma colour-variable collection with two modes. No Figma seat was available for
this job, so the repository ships the same information in two re-importable forms instead of a
cloud file:

* `design/figma/variables.figma.json` - collection name, both mode names, and 104 variables named
  `color/brand/1`, each with a value per mode. A plugin or the Figma REST API can read this
  directly; the shape mirrors the variable model rather than any one tool.
* `design/figma/page-06-chart-light.svg` and `page-06-chart-dark.svg` - the "06 图表与深色模式"
  page as SVG: KPI row, grouped bars, line chart, sequential and diverging strips, the eight
  categorical chips with their adjacent distances, the brand ramp and the surface/text row.
  Each file keeps 104 editable `<text>` layers, so labels stay text rather than outlines.
* `design/palette-source.json` - the single editable colour source; both the SVG pages and the
  token files are generated from it, which is what keeps the drawing and the tokens in sync.

`design/figma/README.md` describes the import path and the exact variable naming.

## Notes

* The chart data is fictional (`Series 1-8`, monthly member counts); no client data is included.
* Example hosts in any text use `example.com`/`example.invalid`; people, teams and companies are
  invented.
* Generated files carry a "generated by" header - change `design/palette-source.json` and rebuild
  instead of editing `tokens/*` by hand.
* Python 3.11 is the tested interpreter; the checkers avoid third-party colour packages so the
  measurements are auditable, and only Pillow is needed to rebuild the PNG screenshots.
