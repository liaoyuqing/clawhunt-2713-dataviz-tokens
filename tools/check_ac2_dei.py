"""AC2 - every adjacent pair in the categorical palette has CIEDE2000 >= 10."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import colorlib as cl  # noqa: E402
from checklib import CHECKS, Report, load_tokens  # noqa: E402

THRESHOLD = 10.0


def palette(tokens: dict, mode: str) -> list[str]:
    return [tokens["color"]["chart"]["categorical"][str(i)]["$value"][mode] for i in range(1, 9)]


def main() -> int:
    tokens = load_tokens()
    report = Report("ac2-dei")
    md = ["# AC2 - CIEDE2000 adjacent colour difference", "",
          "Threshold: every adjacent pair of the 8-colour categorical palette must be",
          "**CIEDE2000 >= 10** (kL = kC = kH = 1). Formula: Sharma, Wu & Dalal (2005).", ""]

    for mode in ("light", "dark"):
        pal = palette(tokens, mode)
        md.append(f"## {mode} mode")
        md.append("")
        md.append("| pair | colour A | colour B | CIEDE2000 | threshold | result |")
        md.append("| --- | --- | --- | --- | --- | --- |")
        values = []
        for i in range(8):
            a, b = pal[i], pal[(i + 1) % 8]
            delta = cl.delta_e2000_hex(a, b)
            values.append((i + 1, (i + 1) % 8 + 1, a, b, delta))
        consecutive = [v for v in values if v[0] < v[1]]
        worst = min(v[4] for v in consecutive)
        for idx, (i, j, a, b, delta) in enumerate(values):
            label = "adjacent" if i < j else "wrap (extra)"
            md.append(f"| {i}-{j} | {a} | {b} | {delta:.2f} | 10 | {'pass' if delta >= THRESHOLD else 'fail'} ({label}) |")
        md.append("")
        report.check(f"ac2.{mode}.adjacent_min", worst >= THRESHOLD, f"min CIEDE2000 over pairs 1-2..7-8 = {worst:.2f} (threshold 10)")
        pair_count = sum(1 for v in consecutive if v[4] >= THRESHOLD)
        report.check(f"ac2.{mode}.all_adjacent_pass", pair_count == 7, f"{pair_count}/7 adjacent pairs at or above 10")
        wrap = values[-1][4]
        report.check(f"ac2.{mode}.wrap", wrap >= THRESHOLD, f"8-1 wrap CIEDE2000 = {wrap:.2f}")

        # optional stronger claim: also true for every pair
        pairs = [(i, j) for i in range(8) for j in range(i + 1, 8)]
        table = [[cl.delta_e2000_hex(pal[i], pal[j]) for j in range(8)] for i in range(8)]
        all_min = min(table[i][j] for i, j in pairs)
        report.check(f"ac2.{mode}.all_pairs_min", all_min >= THRESHOLD, f"min CIEDE2000 over all 28 pairs = {all_min:.2f}")
        md.append("Full 8x8 matrix (CIEDE2000):")
        md.append("")
        md.append("| | " + " | ".join(str(j + 1) for j in range(8)) + " |")
        md.append("| --- | " + " | ".join("---" for _ in range(8)) + " |")
        for i in range(8):
            row = " | ".join(f"{table[i][j]:.1f}" for j in range(8))
            md.append(f"| {i + 1} | {row} |")
        md.append("")

    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / "ac2-dei.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    report.note("full table written to docs/checks/ac2-dei.md")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
