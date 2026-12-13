# AC5 - colour variable collection with light and dark modes

`design/figma/variables.figma.json` is the machine-readable descriptor of the colour
variable collection: one collection, the two modes `light` and `dark`, and one value
per mode per variable. It is generated from `tokens/tokens.json` by
`tools/build_tokens.py`, so the page, the variables and the token file cannot drift.

* collection name: `Brand color`
* modes: ['light', 'dark']
* variables: 104 (one per token, 104 tokens x 2 modes = 208 values)
* editable text layers across both page-06 mocks: 208

