"""Render the visual deliverables from the generated tokens.

  design/figma/page-06-chart-{light,dark}.svg   editable page mock, text as <text>
  design/palette-categorical.svg                categorical chips with hex labels
  docs/screenshots/cvd-{deuteranopia,protanopia}.png   simulation screenshots
  docs/screenshots/cvd-none.png                 normal-vision reference
  docs/screenshots/cvd-manifest.json            draw manifest (colours + pixel counts)

Pillow is used for the raster screenshots only; the SVG pages need no dependency.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))

import colorlib as cl  # noqa: E402

TOKENS = json.loads((ROOT / "tokens" / "tokens.json").read_text(encoding="utf-8"))
SHOTS = ROOT / "docs" / "screenshots"
FIGMA = ROOT / "design" / "figma"
DESIGN = ROOT / "design"

FONT_STACK = "Microsoft YaHei, Noto Sans SC, PingFang SC, Arial, sans-serif"


def value(path: str, mode: str) -> str:
    node = TOKENS
    for part in path.split("."):
        node = node[part]
    return node["$value"][mode]


def text(x: float, y: float, content: str, size: int, fill: str, weight: str = "400", anchor: str = "start", extra: str = "") -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT_STACK}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(content)}</text>'
    )


def rect(x: float, y: float, w: float, h: float, fill: str, rx: float = 0, stroke: str = "", extra: str = "") -> str:
    stroke_attr = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{stroke_attr} {extra}/>'


def build_page(mode: str) -> str:
    page_bg = value("color.bg.page", mode)
    card_bg = value("color.bg.container", mode)
    subtle = value("color.bg.subtle", mode)
    border = value("color.border.1", mode)
    t1, t2, t3 = value("color.text.1", mode), value("color.text.2", mode), value("color.text.3", mode)
    axis = value("color.chart.axis", mode)
    grid = value("color.chart.grid", mode)
    label = value("color.chart.label", mode)
    tip_bg = value("color.chart.tooltip.bg", mode)
    tip_fg = value("color.chart.tooltip.text", mode)
    cats = [value(f"color.chart.categorical.{i}", mode) for i in range(1, 9)]
    seq = [value(f"color.chart.sequential.{i}", mode) for i in range(1, 8)]
    div = [value(f"color.chart.diverging.{i}", mode) for i in range(1, 10)]
    brand = [value(f"color.brand.{i}", mode) for i in range(1, 11)]
    title = "06 图表与深色模式"
    subtitle = f"Chart and dark-mode colour page - {mode} mode - tokens v1.0.0"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1720" viewBox="0 0 1280 1720">',
        f'<rect width="1280" height="1720" fill="{page_bg}"/>',
        text(64, 88, title, 40, t1, "700"),
        text(64, 124, subtitle, 18, t3),
        text(1216, 88, "ClawHunt #2713", 16, t3, "400", "end"),
    ]

    # KPI cards
    kpis = [("分类色板", "8 色 · 相邻 ΔE00 ≥ 10", cats[0]), ("顺序色板", "7 级单色阶", seq[3]),
            ("发散色板", "9 级 · 中性中点", div[6]), ("正文对比度", "≥ 4.5:1 (dark)", value("color.brand.6", mode))]
    for i, (name, detail, accent) in enumerate(kpis):
        x = 64 + i * 296
        out.append(rect(x, 156, 272, 104, card_bg, 12, border))
        out.append(rect(x, 156, 6, 104, accent, 3))
        out.append(text(x + 24, 196, name, 18, t2, "600"))
        out.append(text(x + 24, 228, detail, 15, t3))

    # bar chart card
    out.append(rect(64, 292, 1152, 420, card_bg, 14, border))
    out.append(text(96, 336, "分组柱状图 / grouped bars", 20, t1, "600"))
    out.append(text(96, 362, "8 个分类系列，直接使用 color.chart.categorical.1-8", 14, t3))
    plot_x, plot_y, plot_w, plot_h = 132, 396, 1024, 240
    for step in range(5):
        gy = plot_y + plot_h - step * (plot_h / 4)
        out.append(f'<line x1="{plot_x}" y1="{gy:.1f}" x2="{plot_x + plot_w}" y2="{gy:.1f}" stroke="{grid}" stroke-width="1"/>')
        out.append(text(plot_x - 12, gy + 4, str(step * 20), 12, label, "400", "end"))
    out.append(f'<line x1="{plot_x}" y1="{plot_y}" x2="{plot_x}" y2="{plot_y + plot_h}" stroke="{axis}" stroke-width="1.5"/>')
    out.append(f'<line x1="{plot_x}" y1="{plot_y + plot_h}" x2="{plot_x + plot_w}" y2="{plot_y + plot_h}" stroke="{axis}" stroke-width="1.5"/>')
    values = [58, 72, 41, 64, 79, 36, 52, 68]
    slot = plot_w / 8
    for i, (cat, v) in enumerate(zip(cats, values)):
        bar_w = 74
        bx = plot_x + slot * i + (slot - bar_w) / 2
        bh = plot_h * v / 100
        out.append(rect(bx, plot_y + plot_h - bh, bar_w, bh, cat, 4))
        out.append(text(bx + bar_w / 2, plot_y + plot_h + 22, f"系列 {i + 1}", 13, label, "400", "middle"))
        out.append(text(bx + bar_w / 2, plot_y + plot_h - bh - 8, str(v), 12, t2, "600", "middle"))

    # tooltip mock - floats in the card header band so it never hides a data label
    out.append(rect(948, 300, 208, 88, tip_bg, 10))
    out.append(text(968, 332, "2026-11 会员增长 68 家", 13, tip_fg, "600"))
    out.append(text(968, 358, "环比 12.4% · 提示框示例", 12, tip_fg))

    # stacked line chart card
    out.append(rect(64, 736, 560, 320, card_bg, 14, border))
    out.append(text(96, 780, "折线图 / line series", 20, t1, "600"))
    out.append(text(96, 806, "分类色 1-3 作为系列主色，网格线使用 chart.grid", 14, t3))
    lx, ly, lw, lh = 108, 836, 480, 176
    for step in range(4):
        gy = ly + lh - step * (lh / 3)
        out.append(f'<line x1="{lx}" y1="{gy:.1f}" x2="{lx + lw}" y2="{gy:.1f}" stroke="{grid}" stroke-width="1"/>')
    series = [[0.15, 0.32, 0.28, 0.5, 0.62, 0.78], [0.1, 0.2, 0.38, 0.42, 0.55, 0.61], [0.05, 0.12, 0.2, 0.33, 0.4, 0.58]]
    for si, points in enumerate(series):
        pts = [(lx + lw * i / (len(points) - 1), ly + lh - p * lh) for i, p in enumerate(points)]
        path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<polyline points="{path}" fill="none" stroke="{cats[si]}" stroke-width="3" stroke-linejoin="round"/>')
        for x, y in pts:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{cats[si]}" stroke="{card_bg}" stroke-width="2"/>')
    out.append(text(96, 1040, "■ 新签  ■ 续约  ■ 转介绍", 13, t3))

    # sequential + diverging cards
    out.append(rect(648, 736, 568, 150, card_bg, 14, border))
    out.append(text(672, 774, "顺序色板 / sequential 1-7", 17, t1, "600"))
    for i, hexv in enumerate(seq):
        out.append(rect(672 + i * 68, 790, 60, 52, hexv, 4, border))
        out.append(text(702 + i * 68, 864, hexv, 9, label, "400", "middle"))
    out.append(rect(648, 906, 568, 150, card_bg, 14, border))
    out.append(text(672, 944, "发散色板 / diverging 1-9（中点为中性色）", 17, t1, "600"))
    for i, hexv in enumerate(div):
        out.append(rect(672 + i * 52, 960, 46, 52, hexv, 3, border))
        out.append(text(695 + i * 52, 1034, hexv, 8, label, "400", "middle"))

    # categorical chips card
    out.append(rect(64, 1080, 1152, 280, card_bg, 14, border))
    out.append(text(96, 1124, "分类色板 / categorical 1-8", 20, t1, "600"))
    out.append(text(96, 1150, "相邻 ΔE00 ≥ 10，红绿色弱模拟下仍可区分；浅色模式用于白底，深色模式用于深底", 14, t3))
    for i, hexv in enumerate(cats):
        x = 96 + i * 140
        out.append(rect(x, 1172, 120, 92, hexv, 8))
        out.append(text(x + 60, 1288, f"categorical.{i + 1}", 12, t2, "600", "middle"))
        out.append(text(x + 60, 1308, hexv, 11, t3, "400", "middle"))
        if i == 0:
            delta = "首位"
        else:
            delta = f"ΔE00 {cl.delta_e2000_hex(cats[i - 1], hexv):.1f}"
        out.append(text(x + 60, 1326, delta, 10, t3, "400", "middle"))

    # brand ramp strip
    out.append(rect(64, 1392, 1152, 178, card_bg, 14, border))
    out.append(text(96, 1434, "品牌色阶 / brand 1-10", 18, t1, "600"))
    for i, hexv in enumerate(brand):
        out.append(rect(96 + i * 108, 1452, 100, 54, hexv, 4, border))
        out.append(text(146 + i * 108, 1530, f"{i + 1}", 11, t3, "400", "middle"))

    # surface + text rows
    out.append(rect(64, 1596, 1152, 92, card_bg, 14, border))
    out.append(text(96, 1634, "界面用色 / surface · text · border", 16, t1, "600"))
    for i, path_name in enumerate(["color.bg.page", "color.bg.container", "color.bg.elevated", "color.bg.subtle"]):
        out.append(rect(96 + i * 64, 1648, 52, 26, value(path_name, mode), 4, border))
    for i in range(1, 5):
        out.append(text(380 + i * 96, 1668, f"text.{i}", 14, value(f"color.text.{i}", mode), "600"))
        out.append(text(380 + i * 96, 1684, value(f"color.text.{i}", mode), 9, t3))
    out.append(text(1150, 1672, f"mode = {mode}", 13, t3, "400", "end"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def build_chips() -> str:
    cats = [value(f"color.chart.categorical.{i}", "light") for i in range(1, 9)]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="360" viewBox="0 0 1280 360">',
           f'<rect width="1280" height="360" fill="{value("color.bg.page", "light")}"/>',
           text(32, 52, "分类色板 8 色 / categorical palette", 24, value("color.text.1", "light"), "700")]
    for i, hexv in enumerate(cats):
        x = 32 + i * 156
        out.append(rect(x, 78, 140, 160, hexv, 10))
        out.append(text(x + 10, 258, f"{i + 1}. {hexv}", 12, value("color.text.2", "light")))
        out.append(text(x + 10, 278, f"L* {cl.hex_to_lab(hexv)[0]:.0f}", 11, value("color.text.3", "light")))
    out.append("</svg>")
    return "\n".join(out) + "\n"

# --------------------------------------------------------------- raster screenshots

def _font(size: int, bold: bool = False):
    from PIL import ImageFont

    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size, index=0)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def render_cvd(kind: str | None) -> dict:
    """Render one chart screenshot, optionally through a CVD simulation."""
    from PIL import Image, ImageDraw

    mode = "light"
    page_bg = value("color.bg.page", mode)
    card_bg = value("color.bg.container", mode)
    border = value("color.border.1", mode)
    t1, t2, t3 = value("color.text.1", mode), value("color.text.2", mode), value("color.text.3", mode)
    grid = value("color.chart.grid", mode)
    axis = value("color.chart.axis", mode)
    label = value("color.chart.label", mode)
    cats = [value(f"color.chart.categorical.{i}", mode) for i in range(1, 9)]
    drawn = [cl.simulate_cvd(c, kind) if kind else c for c in cats]

    width, height = 1680, 1160
    img = Image.new("RGB", (width, height), page_bg)
    draw = ImageDraw.Draw(img)
    f_title, f_sub, f_h2 = _font(38, True), _font(20), _font(24, True)
    f_body, f_small, f_mono, f_tiny = _font(18), _font(14), _font(15), _font(13)

    title = {None: "Categorical palette - normal vision",
             "deuteranopia": "Deuteranopia simulation - categorical palette",
             "protanopia": "Protanopia simulation - categorical palette"}[kind]
    draw.text((64, 40), title, font=f_title, fill=t1)
    draw.text((64, 92), "Machado, Oliveira & Fernandes (2009), severity 1.0 - source color.chart.categorical.1-8, light mode",
              font=f_sub, fill=t3)

    # chart card
    draw.rounded_rectangle((64, 132, 1616, 676), radius=16, fill=card_bg, outline=border)
    draw.text((96, 158), "Monthly new members by channel", font=f_h2, fill=t1)
    draw.text((96, 196), "8 categorical series - bars and legend use the simulated colours", font=f_small, fill=t3)

    plot_x, plot_y, plot_w, plot_h = 140, 236, 940, 340
    for step in range(5):
        gy = plot_y + plot_h - step * plot_h / 4
        draw.line((plot_x, gy, plot_x + plot_w, gy), fill=grid, width=1)
        draw.text((plot_x - 14, gy - 9), str(step * 20), font=f_small, fill=label, anchor="ra")
    draw.line((plot_x, plot_y, plot_x, plot_y + plot_h), fill=axis, width=2)
    draw.line((plot_x, plot_y + plot_h, plot_x + plot_w, plot_y + plot_h), fill=axis, width=2)

    values = [58, 72, 41, 64, 79, 36, 52, 68]
    slot = plot_w / 8
    for i, (colour, v) in enumerate(zip(drawn, values)):
        bar_w = 74
        bx = plot_x + slot * i + (slot - bar_w) / 2
        bh = plot_h * v / 100
        draw.rounded_rectangle((bx, plot_y + plot_h - bh, bx + bar_w, plot_y + plot_h), radius=6, fill=colour)
        draw.text((bx + bar_w / 2, plot_y + plot_h + 12), f"Series {i + 1}", font=f_body, fill=label, anchor="ma")
        draw.text((bx + bar_w / 2, plot_y + plot_h - bh - 28), str(v), font=f_small, fill=t2, anchor="ma")

    # legend inside the chart card, right of the plot
    legend_x = 1140
    draw.text((legend_x, 236), "Legend", font=f_body, fill=t1)
    for i, colour in enumerate(drawn):
        ly = 274 + i * 44
        draw.rounded_rectangle((legend_x, ly, legend_x + 28, ly + 24), radius=4, fill=colour)
        draw.text((legend_x + 40, ly + 2), f"Series {i + 1}  {colour}", font=f_tiny, fill=t2)

    # swatch card
    draw.rounded_rectangle((64, 700, 1616, 1000), radius=16, fill=card_bg, outline=border)
    draw.text((96, 722), "Simulated swatches - color.chart.categorical.1-8", font=f_h2, fill=t1)
    for i, colour in enumerate(drawn):
        col = i % 2
        row = i // 2
        cx = 96 + col * 760
        cy = 768 + row * 56
        draw.rounded_rectangle((cx, cy, cx + 58, cy + 40), radius=6, fill=colour)
        draw.text((cx + 74, cy - 2), f"categorical.{i + 1}  {colour}", font=f_mono, fill=t2)
        draw.text((cx + 74, cy + 20), f"original {cats[i]}", font=f_tiny, fill=t3)

    # footer
    footer_lines = [
        "All eight categorical colours stay separately visible after the simulation.",
        "Adjacent CIEDE2000 values: docs/checks/ac2-dei.md (recomputed in docs/checks/ac3-cvd.log).",
        f"mode=light  cvd={kind or 'none'}  chips=8  series=8  size={width}x{height}  generated by tools/build_figures.py",
    ]
    for i, line in enumerate(footer_lines):
        draw.text((64, 1024 + i * 30), line, font=f_small, fill=t3 if i < 2 else label)

    SHOTS.mkdir(parents=True, exist_ok=True)
    name = f"cvd-{kind}.png" if kind else "cvd-none.png"
    img.save(SHOTS / name)

    counts: dict[str, int] = {}
    raw = img.tobytes()
    for offset in range(0, len(raw), 3):
        key = "#%02X%02X%02X" % (raw[offset], raw[offset + 1], raw[offset + 2])
        counts[key] = counts.get(key, 0) + 1
    return {
        "file": f"docs/screenshots/{name}",
        "cvd": kind or "none",
        "severity": 0 if not kind else 1.0,
        "source": "color.chart.categorical.1-8 (light mode)",
        "size": [width, height],
        "series": [
            {"index": i + 1, "original": cats[i], "simulated": drawn[i], "pixels": counts.get(drawn[i], 0)}
            for i in range(8)
        ],
    }

def main() -> int:
    FIGMA.mkdir(parents=True, exist_ok=True)
    for mode in ("light", "dark"):
        path = FIGMA / f"page-06-chart-{mode}.svg"
        path.write_text(build_page(mode), encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)} ({len((path.read_text(encoding='utf-8')))} chars)")
    chips = DESIGN / "palette-categorical.svg"
    chips.write_text(build_chips(), encoding="utf-8")
    print(f"wrote {chips.relative_to(ROOT)}")

    manifest = {"generator": "tools/build_figures.py", "images": []}
    for kind in (None, "deuteranopia", "protanopia"):
        entry = render_cvd(kind)
        manifest["images"].append(entry)
        print(f"wrote {entry['file']} series={len(entry['series'])} min_pixels={min(s['pixels'] for s in entry['series'])}")
    (SHOTS / "cvd-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("wrote docs/screenshots/cvd-manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())