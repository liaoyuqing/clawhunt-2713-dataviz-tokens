"""AC3 - two CVD simulation screenshots, all 8 categorical colours visible."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import colorlib as cl  # noqa: E402
from checklib import CHECKS, ROOT, Report, load_tokens  # noqa: E402

SHOTS = ROOT / "docs" / "screenshots"
THRESHOLD = 10.0
MIN_PIXELS = 1000


def main() -> int:
    tokens = load_tokens()
    cats = [tokens["color"]["chart"]["categorical"][str(i)]["$value"]["light"] for i in range(1, 9)]
    manifest = json.loads((SHOTS / "cvd-manifest.json").read_text(encoding="utf-8"))
    by_file = {entry["file"].split("/")[-1]: entry for entry in manifest["images"]}
    report = Report("ac3-cvd")
    md = ["# AC3 - colour-vision-deficiency simulation screenshots", "",
          "Two screenshots (deuteranopia, protanopia) plus a normal-vision reference.",
          "Simulation: Machado, Oliveira & Fernandes (2009), severity 1.0, applied in linear RGB.",
          "Every screenshot draws the same 8 categorical series and 8 chips; the checker",
          "re-opens each PNG and counts the pixels of every simulated colour.", ""]

    try:
        from PIL import Image
    except ImportError:
        report.check("ac3.pillow", False, "Pillow is required to inspect the screenshots (pip install -r requirements.txt)")
        return report.finish()

    for kind in ("deuteranopia", "protanopia"):
        name = f"cvd-{kind}.png"
        path = SHOTS / name
        simulated = [cl.simulate_cvd(c, kind) for c in cats]
        report.check(f"ac3.{kind}.file_exists", path.exists(), f"{name} exists={path.exists()}")
        if not path.exists():
            continue
        with Image.open(path) as image:
            image = image.convert("RGB")
            size = image.size
            pixels = Counter("#%02X%02X%02X" % (image.getpixel((x, y))) for y in range(0, size[1], 2) for x in range(0, size[0], 2))
        expected_size = tuple(by_file[name]["size"])
        report.check(f"ac3.{kind}.size", size == expected_size, f"size={size} manifest={expected_size}")
        md.append(f"## {name}")
        md.append("")
        md.append(f"Size: {size[0]}x{size[1]} px. Sampling every 2nd pixel on both axes.")
        md.append("")
        md.append("| series | original | simulated | sampled pixels | visible |")
        md.append("| --- | --- | --- | --- | --- |")
        seen = 0
        for i, colour in enumerate(simulated):
            count = pixels.get(colour, 0)
            visible = count >= MIN_PIXELS // 4
            seen += 1 if visible else 0
            md.append(f"| {i + 1} | {cats[i]} | {colour} | {count} | {'yes' if visible else 'no'} |")
        md.append("")
        report.check(f"ac3.{kind}.all_eight_visible", seen == 8, f"{seen}/8 simulated colours found with at least {MIN_PIXELS // 4} sampled pixels")

        adjacent = [cl.delta_e2000_hex(simulated[i], simulated[(i + 1) % 8]) for i in range(8)]
        worst = min(adjacent)
        report.check(f"ac3.{kind}.adjacent_after_simulation", worst >= THRESHOLD, f"min adjacent CIEDE2000 after simulation = {worst:.2f} (threshold 10)")
        pairs = [(i, j) for i in range(8) for j in range(i + 1, 8)]
        all_min = min(cl.delta_e2000_hex(simulated[i], simulated[j]) for i, j in pairs)
        report.check(f"ac3.{kind}.all_pairs_after_simulation", all_min >= THRESHOLD, f"min CIEDE2000 over all 28 simulated pairs = {all_min:.2f}")
        md.append(f"Adjacent CIEDE2000 after simulation: min {worst:.2f}; all-pairs min {all_min:.2f}.")
        md.append("")

    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / "ac3-cvd.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    report.note("detail table written to docs/checks/ac3-cvd.md")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
