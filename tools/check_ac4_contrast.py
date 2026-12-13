"""AC4 - every body-text combination in dark mode reaches 4.5:1 (WCAG AA)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import colorlib as cl  # noqa: E402
from checklib import CHECKS, Report, load_tokens  # noqa: E402

BODY_THRESHOLD = 4.5
GRAPHIC_THRESHOLD = 3.0


def main() -> int:
    tokens = load_tokens()
    report = Report("ac4-contrast")

    def val(path: str, mode: str) -> str:
        node = tokens
        for part in path.split("."):
            node = node[part]
        return node["$value"][mode]

    md = ["# AC4 - body-text contrast, dark mode (and light mode for comparison)", "",
          "WCAG 2.2 contrast ratio, threshold **4.5:1** for body text.",
          "Dark values come from `color.text.1-4` on `color.bg.page`, `color.bg.container`,",
          "`color.bg.elevated` and `color.bg.subtle`.", ""]

    for mode in ("dark", "light"):
        md.append(f"## {mode} mode")
        md.append("")
        md.append("| foreground | background | ratio | threshold | result |")
        md.append("| --- | --- | --- | --- | --- |")
        rows = []
        for t in range(1, 5):
            for bg in ("bg.page", "bg.container", "bg.elevated", "bg.subtle"):
                if mode == "dark" and bg == "bg.subtle" and t < 4:
                    pass
                fg_hex, bg_hex = val(f"color.text.{t}", mode), val(f"color.{bg}", mode)
                ratio = cl.contrast_ratio(fg_hex, bg_hex)
                rows.append((f"text.{t}", bg, fg_hex, bg_hex, ratio))
        worst = min(r[4] for r in rows)
        for fg, bg, fg_hex, bg_hex, ratio in rows:
            md.append(f"| {fg} {fg_hex} | {bg} {bg_hex} | {ratio:.2f} | 4.5 | {'pass' if ratio >= BODY_THRESHOLD else 'fail'} |")
        md.append("")
        report.check(f"ac4.{mode}.body_combinations", worst >= BODY_THRESHOLD,
                     f"{len(rows)} body combinations, min ratio {worst:.2f} (threshold 4.5)")

        extra = [
            ("chart.label", "bg.container"),
            ("chart.label", "bg.page"),
            ("chart.tooltip.text", "chart.tooltip.bg"),
            ("text.1", "bg.elevated"),
        ]
        for fg, bg in extra:
            ratio = cl.contrast_ratio(val(f"color.{fg}", mode), val(f"color.{bg}", mode))
            report.check(f"ac4.{mode}.text.{fg}_on_{bg}", ratio >= BODY_THRESHOLD, f"ratio {ratio:.2f}")
            md.append(f"* additional text pair {fg} on {bg}: {ratio:.2f}")
        md.append("")

        for fg, bg in (("chart.axis", "bg.page"), ("chart.axis", "bg.container"), ("border.3", "bg.container"), ("border.3", "bg.page")):
            ratio = cl.contrast_ratio(val(f"color.{fg}", mode), val(f"color.{bg}", mode))
            report.check(f"ac4.{mode}.graphic.{fg}_on_{bg}", ratio >= GRAPHIC_THRESHOLD, f"ratio {ratio:.2f} (graphic objects, threshold 3.0)")
            md.append(f"* graphic {fg} on {bg}: {ratio:.2f}")
        md.append("")

    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / "ac4-contrast.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    report.note("table written to docs/checks/ac4-contrast.md")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
