"""AC1 - tokens.json is valid JSON and carries every agreed key, both modes."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import HEX, Report, ROOT, flatten  # noqa: E402

REQUIRED = {}
for family, steps in (("brand", 10), ("success", 10), ("warning", 10), ("error", 10), ("info", 10), ("gray", 14)):
    REQUIRED[f"color.{family}"] = [f"color.{family}.{i}" for i in range(1, steps + 1)]
REQUIRED["color.chart"] = (
    [f"color.chart.categorical.{i}" for i in range(1, 9)]
    + [f"color.chart.sequential.{i}" for i in range(1, 8)]
    + [f"color.chart.diverging.{i}" for i in range(1, 10)]
)


def main() -> int:
    report = Report("ac1-tokens")
    raw = (ROOT / "tokens" / "tokens.json").read_text(encoding="utf-8")
    try:
        tokens = json.loads(raw)
        report.check("ac1.json_syntax", True, f"json.loads accepted {len(raw)} bytes")
    except json.JSONDecodeError as exc:
        report.check("ac1.json_syntax", False, f"json.loads rejected: {exc}")
        return report.finish()

    # duplicate keys would be silently collapsed by json.loads
    duplicates: list[str] = []

    def hook(pairs):
        seen = set()
        for key, _ in pairs:
            if key in seen:
                duplicates.append(key)
            seen.add(key)
        return dict(pairs)

    json.loads(raw, object_pairs_hook=hook)
    report.check("ac1.no_duplicate_keys", not duplicates, f"duplicates={duplicates or 'none'}")

    pairs = flatten(tokens["color"], "color")
    names = [name for name, _ in pairs]
    report.note(f"# {len(names)} colour keys, each with light and dark")
    report.note("")
    report.note("| key | light | dark |")
    report.note("| --- | --- | --- |")
    for name, node in pairs:
        report.note(f"| {name} | {node['$value']['light']} | {node['$value']['dark']} |")
    report.note("")

    missing: list[str] = []
    for group, wanted in REQUIRED.items():
        present = {name for name in names if name.startswith(group + ".")}
        absent = sorted(set(wanted) - present)
        missing.extend(absent)
        report.check(f"ac1.group.{group}", not absent, f"{len(wanted)} required, {len(present)} present, missing={absent or 'none'}")
    report.check("ac1.required_keys", not missing, f"missing={missing or 'none'}")

    bad_hex: list[str] = []
    bad_value: list[str] = []
    for name, node in pairs:
        value = node.get("$value")
        if not isinstance(value, dict) or set(value) != {"light", "dark"}:
            bad_value.append(name)
            continue
        for mode in ("light", "dark"):
            if not HEX.match(str(value[mode])):
                bad_hex.append(f"{name}.{mode}={value[mode]}")
    report.check("ac1.modes_present", not bad_value, f"tokens without exactly light+dark: {bad_value or 'none'}")
    report.check("ac1.hex_format", not bad_hex, f"invalid hex: {bad_hex or 'none'}")

    typed = [name for name, node in pairs if node.get("$type") != "color"]
    report.check("ac1.type_color", not typed, f"non-color tokens: {typed or 'none'}")

    counts: dict[str, int] = {}
    for name in names:
        head = ".".join(name.split(".")[:2])
        counts[head] = counts.get(head, 0) + 1
    report.note("")
    report.note("# group counts")
    for head in sorted(counts):
        report.note(f"| {head} | {counts[head]} |")
    report.note("")
    report.note(f"keys_required={sum(len(v) for v in REQUIRED.values())} keys_total={len(names)}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
