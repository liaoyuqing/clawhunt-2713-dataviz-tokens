"""AC5 - the colour variable collection has light and dark modes; page 06 exists."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import CHECKS, ROOT, Report, flatten, load_tokens  # noqa: E402


def rgb_to_hex(value: dict) -> str:
    channels = [max(0, min(255, round(value[key] * 255))) for key in ("r", "g", "b")]
    return "#%02X%02X%02X" % tuple(channels)


def main() -> int:
    tokens = load_tokens()
    doc = json.loads((ROOT / "design" / "figma" / "variables.figma.json").read_text(encoding="utf-8"))
    report = Report("ac5-modes")
    md = ["# AC5 - colour variable collection with light and dark modes", "",
          "`design/figma/variables.figma.json` is the machine-readable descriptor of the colour",
          "variable collection: one collection, the two modes `light` and `dark`, and one value",
          "per mode per variable. It is generated from `tokens/tokens.json` by",
          "`tools/build_tokens.py`, so the page, the variables and the token file cannot drift.", ""]

    collections = doc.get("collections", [])
    report.check("ac5.one_collection", len(collections) == 1, f"collections={len(collections)}")
    collection = collections[0]
    modes = collection.get("modes", [])
    report.check("ac5.two_modes", modes == ["light", "dark"], f"modes={modes}")

    variables = collection.get("variables", [])
    token_pairs = flatten(tokens["color"], "color")
    report.check("ac5.variable_count", len(variables) == len(token_pairs), f"variables={len(variables)} tokens={len(token_pairs)}")

    names = [v["name"] for v in variables]
    report.check("ac5.unique_names", len(set(names)) == len(names), f"unique={len(set(names))} total={len(names)}")
    expected = {name.replace(".", "/") for name, _ in token_pairs}
    missing = sorted(expected - set(names))
    extra = sorted(set(names) - expected)
    report.check("ac5.names_match_tokens", not missing and not extra, f"missing={missing[:4] or 'none'} extra={extra[:4] or 'none'}")

    bad_mode: list[str] = []
    bad_value: list[str] = []
    mismatched: list[str] = []
    by_name = {v["name"]: v for v in variables}
    for name, node in token_pairs:
        variable = by_name.get(name.replace(".", "/"))
        if not variable:
            continue
        values = variable.get("valuesByMode", {})
        if set(values) != {"light", "dark"}:
            bad_mode.append(name)
            continue
        for mode in ("light", "dark"):
            entry = values[mode]
            if not all(0 <= entry[k] <= 1 for k in ("r", "g", "b")):
                bad_value.append(f"{name}.{mode}")
            elif rgb_to_hex(entry) != node["$value"][mode]:
                mismatched.append(f"{name}.{mode} {rgb_to_hex(entry)}!={node['$value'][mode]}")
    report.check("ac5.values_for_both_modes", not bad_mode, f"variables missing a mode: {bad_mode or 'none'}")
    report.check("ac5.values_in_unit_range", not bad_value, f"out-of-range channels: {bad_value or 'none'}")
    report.check("ac5.values_match_tokens", not mismatched, f"{len(token_pairs) * 2} mode values compared, mismatches={mismatched or 'none'}")

    # page 06 mock: valid SVG, editable text layers, palette actually drawn
    text_total = 0
    for mode in ("light", "dark"):
        path = ROOT / "design" / "figma" / f"page-06-chart-{mode}.svg"
        report.check(f"ac5.page06_{mode}_exists", path.exists(), str(path.relative_to(ROOT)))
        if not path.exists():
            continue
        tree = ET.parse(path)
        root = tree.getroot()
        texts = [node for node in root.iter() if node.tag.endswith("text")]
        text_total += len(texts)
        report.check(f"ac5.page06_{mode}_text_layers", len(texts) >= 25, f"{len(texts)} editable <text> layers")
        content = path.read_text(encoding="utf-8")
        palette_hexes = [tokens["color"]["chart"]["categorical"][str(i)]["$value"][mode] for i in range(1, 9)]
        missing_colours = [hexv for hexv in palette_hexes if hexv not in content]
        report.check(f"ac5.page06_{mode}_palette", not missing_colours, f"8 categorical colours present, missing={missing_colours or 'none'}")
        title_ok = "06" in content and "图表与深色模式" in content
        report.check(f"ac5.page06_{mode}_title", title_ok, "page title 06 图表与深色模式 present")

    # per-mode DTCG exports exist and are strict
    for mode in ("light", "dark"):
        path = ROOT / "tokens" / f"tokens.{mode}.json"
        single = json.loads(path.read_text(encoding="utf-8"))
        flat = flatten(single["color"], "color")
        strings = [n for n, node in flat if isinstance(node["$value"], str)]
        report.check(f"ac5.strict_{mode}_export", len(strings) == len(flat) and len(flat) == len(token_pairs),
                     f"{len(strings)}/{len(flat)} tokens are single-mode strings")

    md.append(f"* collection name: `{collection.get('name')}`")
    md.append(f"* modes: {modes}")
    md.append(f"* variables: {len(variables)} (one per token, {len(token_pairs)} tokens x 2 modes = {len(token_pairs) * 2} values)")
    md.append(f"* editable text layers across both page-06 mocks: {text_total}")
    md.append("")
    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / "ac5-modes.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    report.note("summary written to docs/checks/ac5-modes.md")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
