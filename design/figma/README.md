# Figma import notes

This folder holds the Figma-shaped output of `tools/build_tokens.py` and `tools/build_figures.py`.
No Figma account was used to produce them; both files are generated from
`design/palette-source.json`, which is the editable source of truth.

## variables.figma.json

```json
{
  "collections": [
    {
      "name": "Brand color",
      "modes": ["light", "dark"],
      "variables": [
        { "name": "color/brand/1", "type": "COLOR",
          "valuesByMode": { "light": {"r": 0.933, "g": 0.953, "b": 1.0},
                            "dark":  {"r": 0.063, "g": 0.102, "b": 0.180} } }
      ]
    }
  ]
}
```

* One collection, `Brand color`, with the modes `light` and `dark` in that order.
* 104 variables, one per token key, named with slashes (`color/chart/categorical/1`) so Figma
  groups them the same way the token file nests them.
* Channels are 0-1 floats, which is what the Figma variables API stores;
  `tools/check_ac5_modes.py` converts them back to hex and compares against `tokens/tokens.json`
  for all 208 mode values.

## Importing into Figma

1. Create a colour variable collection, add the modes `light` and `dark` in that order, and name
   the collection `Brand color`.
2. Run a small plugin that reads `variables.figma.json` and creates one variable per entry with
   `figma.variables.createVariable(name, collection, "COLOR")`, then
   `variable.setValueForMode(modeId, {r, g, b, a: 1})`. The file is intentionally plain JSON so
   the plugin body is a loop over `collections[0].variables`.
3. Import `page-06-chart-light.svg` and `page-06-chart-dark.svg` to get the page; text stays
   editable because every label is a `<text>` element (104 per file).

## Why SVG and JSON instead of a .fig file

A `.fig` file is opaque, so a reviewer cannot diff it or re-measure it. The SVG pages and the
variable descriptor are readable, diffable and regenerable with one command
(`python tools/build_figures.py`), and the checkers read the same files the client would import.
