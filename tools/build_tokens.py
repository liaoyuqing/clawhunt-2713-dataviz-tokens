"""Build every token artefact from design/palette-source.json.

Outputs (all deterministic, re-running gives byte-identical files):
  tokens/tokens.json          two-mode design-token source (W3C DTCG key shape)
  tokens/tokens.light.json    strict single-mode DTCG export for tooling
  tokens/tokens.dark.json
  tokens/tokens.css           CSS custom properties for light + dark
  tokens/tokens.ts            typed TS export used by the workbench
  design/figma/variables.figma.json   variable collection descriptor, 2 modes
  docs/tokens-keys.md         full key inventory (AC1 key list)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))

import colorlib as cl  # noqa: E402

SRC = ROOT / "design" / "palette-source.json"
MODES = ("light", "dark")


def ramp(anchors: list[str], base_step: int, steps: int) -> list[str]:
    """Interpolate ``steps`` colours through three Lab anchors.

    ``base_step`` is 1-based: that step lands exactly on the middle anchor, so
    the primary shade of a family is a designed value rather than a by-product
    of interpolation.
    """
    if len(anchors) != 3:
        raise ValueError("a ramp needs exactly three anchors")
    if steps < 3:
        raise ValueError("a ramp needs at least three steps")
    base_pos = (base_step - 1) / (steps - 1)
    if not 0 < base_pos < 1:
        raise ValueError(f"base_step {base_step} must sit inside 2..{steps - 1}")
    out: list[str] = []
    for i in range(steps):
        t = i / (steps - 1)
        if t <= base_pos:
            u = t / base_pos
            out.append(cl.mix_hex(anchors[0], anchors[1], u))
        else:
            u = (t - base_pos) / (1 - base_pos)
            out.append(cl.mix_hex(anchors[1], anchors[2], u))
    out[0] = anchors[0].upper()
    out[base_step - 1] = anchors[1].upper()
    out[-1] = anchors[2].upper()
    return out


def token(light: str, dark: str, description: str | None = None) -> dict:
    node = {"$type": "color", "$value": {"light": light.upper(), "dark": dark.upper()}}
    if description:
        node["$description"] = description
    return node


def build() -> dict:
    source = json.loads(SRC.read_text(encoding="utf-8"))
    color: dict = {}

    for family in source["families"]:
        light = ramp(family["light"], family["base_step"], family["steps"])
        dark = ramp(family["dark"], family["base_step"], family["steps"])
        group = {
            str(i + 1): token(light[i], dark[i], f"{family['label']} step {i + 1} of {family['steps']}")
            for i in range(family["steps"])
        }
        color[family["key"]] = group

    chart: dict = {}
    cat = source["categorical"]
    chart["categorical"] = {
        str(i + 1): token(cat["light"][i], cat["dark"][i], "Categorical series %d" % (i + 1))
        for i in range(len(cat["light"]))
    }
    seq = source["sequential"]
    chart["sequential"] = {
        str(i + 1): token(seq["light"][i], seq["dark"][i], "Sequential ramp level %d" % (i + 1))
        for i in range(len(seq["light"]))
    }
    div = source["diverging"]
    chart["diverging"] = {
        str(i + 1): token(div["light"][i], div["dark"][i], "Diverging ramp level %d" % (i + 1))
        for i in range(len(div["light"]))
    }
    for key, pair in source["ui"]["chart"].items():
        if isinstance(pair, dict):
            chart[key] = {
                sub: token(sub_pair[0], sub_pair[1], f"Chart element: {key}.{sub}")
                for sub, sub_pair in pair.items()
            }
        else:
            chart[key] = token(pair[0], pair[1], "Chart element: %s" % key)
    color["chart"] = chart

    for group_key in ("bg", "text", "border"):
        color[group_key] = {
            key: token(pair[0], pair[1], f"{group_key} token {key}")
            for key, pair in source["ui"][group_key].items()
        }

    return {
        "$description": (
            "Data-visualisation and dark-mode colour system for the member-space platform. "
            "Each token carries both mode values; tokens.light.json / tokens.dark.json are the "
            "strict single-mode DTCG views of the same data."
        ),
        "$extensions": {"com.memberplatform.modes": ["light", "dark"]},
        "color": {"$type": "color", **color},
    }


def flatten(node: dict, prefix: str = "") -> list[tuple[str, dict]]:
    out: list[tuple[str, dict]] = []
    for key, value in node.items():
        if key.startswith("$") or not isinstance(value, dict):
            continue
        path = f"{prefix}.{key}" if prefix else key
        if "$value" in value:
            out.append((path, value))
        else:
            out.extend(flatten(value, path))
    return out


def strict_mode(tokens: dict, mode: str) -> dict:
    doc = {"$description": f"Strict single-mode DTCG export ({mode}).", "color": {}}

    def walk(node: dict, target: dict) -> None:
        for key, value in node.items():
            if key.startswith("$"):
                continue
            if "$value" in value:
                target[key] = {"$type": "color", "$value": value["$value"][mode]}
            else:
                child: dict = {}
                target[key] = child
                walk(value, child)

    walk(tokens["color"], doc["color"])
    return doc


def css(tokens: dict) -> str:
    pairs = flatten(tokens["color"], "color")
    head = ["/* generated by tools/build_tokens.py - do not edit by hand */"]
    for mode, selector in (("light", ":root"), ("dark", ":root[data-theme=\"dark\"]")):
        head.append("")
        head.append(selector + " {")
        for name, node in pairs:
            var = "--" + name.replace(".", "-")
            head.append(f"  {var}: {node['$value'][mode]};")
        head.append("}")
    head.append("")
    head.append("@media (prefers-color-scheme: dark) {")
    head.append("  :root:not([data-theme=\"light\"]) {")
    for name, node in pairs:
        head.append(f"    --{name.replace('.', '-')}: {node['$value']['dark']};")
    head.append("  }")
    head.append("}")
    head.append("")
    return "\n".join(head)


def typescript(tokens: dict) -> str:
    pairs = flatten(tokens["color"], "color")
    out = [
        "// generated by tools/build_tokens.py - do not edit by hand",
        'export type Mode = "light" | "dark";',
        "",
        "export const tokens = {",
    ]
    for name, node in pairs:
        out.append(
            f'  "{name}": {{ light: "{node["$value"]["light"]}", dark: "{node["$value"]["dark"]}" }},'
        )
    out.append("} as const satisfies Record<string, Record<Mode, string>>;")
    out.append("")
    out.append("export type TokenName = keyof typeof tokens;")
    out.append("")
    out.append("export function token(name: TokenName, mode: Mode): string {")
    out.append("  return tokens[name][mode];")
    out.append("}")
    out.append("")
    return "\n".join(out)


def figma(tokens: dict) -> dict:
    variables = []
    for name, node in flatten(tokens["color"], "color"):
        values = {}
        for mode in MODES:
            r, g, b = cl.parse_hex(node["$value"][mode])
            values[mode] = {"r": round(r / 255, 6), "g": round(g / 255, 6), "b": round(b / 255, 6), "a": 1}
        variables.append({
            "name": name.replace(".", "/"),
            "type": "COLOR",
            "scopes": ["ALL_SCOPES"],
            "description": node.get("$description", ""),
            "valuesByMode": values,
        })
    return {
        "$comment": (
            "Descriptor for a Figma colour variable collection with the two modes light and dark. "
            "Generated from tokens/tokens.json; the key names match color/brand/1 style paths."
        ),
        "collections": [
            {
                "name": "Brand color",
                "modes": ["light", "dark"],
                "variables": variables,
            }
        ],
    }


def keys_doc(tokens: dict) -> str:
    groups: dict[str, list[tuple[str, dict]]] = {}
    for name, node in flatten(tokens["color"], "color"):
        group = ".".join(name.split(".")[:2])
        groups.setdefault(group, []).append((name, node))
    lines = [
        "# Token key inventory",
        "",
        "Generated by `python tools/build_tokens.py` together with `tokens/tokens.json`.",
        "Every key below carries a `light` and a `dark` value.",
        "",
        "| key | light | dark |",
        "| --- | --- | --- |",
    ]
    for name, node in flatten(tokens["color"], "color"):
        lines.append(f"| `{name}` | `{node['$value']['light']}` | `{node['$value']['dark']}` |")
    lines.append("")
    lines.append("| group | keys |")
    lines.append("| --- | --- |")
    for group in sorted(groups):
        lines.append(f"| `{group}` | {len(groups[group])} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    tokens = build()
    (ROOT / "tokens").mkdir(exist_ok=True)
    (ROOT / "tokens" / "tokens.json").write_text(json.dumps(tokens, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for mode in MODES:
        doc = strict_mode(tokens, mode)
        (ROOT / "tokens" / f"tokens.{mode}.json").write_text(
            json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    (ROOT / "tokens" / "tokens.css").write_text(css(tokens), encoding="utf-8")
    (ROOT / "tokens" / "tokens.ts").write_text(typescript(tokens), encoding="utf-8")
    (ROOT / "design" / "figma").mkdir(parents=True, exist_ok=True)
    (ROOT / "design" / "figma" / "variables.figma.json").write_text(
        json.dumps(figma(tokens), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "tokens-keys.md").write_text(keys_doc(tokens), encoding="utf-8")

    pairs = flatten(tokens["color"], "color")
    print(f"tokens written: {len(pairs)} keys, 2 modes each")
    counts: dict[str, int] = {}
    for name, _ in pairs:
        counts[".".join(name.split(".")[:2])] = counts.get(".".join(name.split(".")[:2]), 0) + 1
    for group in sorted(counts):
        print(f"  {group}: {counts[group]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())