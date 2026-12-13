"""Acceptance tests for the token set. Run with: python -m pytest -q"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import colorlib as cl  # noqa: E402
from checklib import flatten  # noqa: E402

THRESHOLD = 10.0


@pytest.fixture(scope="module")
def tokens() -> dict:
    return json.loads((ROOT / "tokens" / "tokens.json").read_text(encoding="utf-8"))


def token(tokens: dict, path: str, mode: str) -> str:
    node = tokens
    for part in path.split("."):
        node = node[part]
    return node["$value"][mode]


def categorical(tokens: dict, mode: str) -> list[str]:
    return [token(tokens, f"color.chart.categorical.{i}", mode) for i in range(1, 9)]


def test_tokens_json_has_all_agreed_keys(tokens: dict) -> None:
    names = {name for name, _ in flatten(tokens["color"], "color")}
    expected = {
        f"color.{family}.{i}"
        for family, steps in (("brand", 10), ("success", 10), ("warning", 10), ("error", 10), ("info", 10), ("gray", 14))
        for i in range(1, steps + 1)
    }
    expected |= {f"color.chart.categorical.{i}" for i in range(1, 9)}
    expected |= {f"color.chart.sequential.{i}" for i in range(1, 8)}
    expected |= {f"color.chart.diverging.{i}" for i in range(1, 10)}
    assert expected <= names
    assert len(names) == 104


def test_every_token_has_two_modes(tokens: dict) -> None:
    for name, node in flatten(tokens["color"], "color"):
        assert set(node["$value"]) == {"light", "dark"}, name
        for mode in ("light", "dark"):
            assert node["$value"][mode].startswith("#") and len(node["$value"][mode]) == 7, name


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_categorical_adjacent_delta_e(tokens: dict, mode: str) -> None:
    pal = categorical(tokens, mode)
    for i in range(7):
        assert cl.delta_e2000_hex(pal[i], pal[i + 1]) >= THRESHOLD, (mode, i + 1, i + 2)


@pytest.mark.parametrize("kind", ["deuteranopia", "protanopia"])
def test_categorical_simulation_separation(tokens: dict, kind: str) -> None:
    pal = [cl.simulate_cvd(c, kind) for c in categorical(tokens, "light")]
    for i in range(8):
        assert cl.delta_e2000_hex(pal[i], pal[(i + 1) % 8]) >= THRESHOLD, (kind, i)


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_body_text_contrast(tokens: dict, mode: str) -> None:
    for t in range(1, 5):
        for bg in ("bg.page", "bg.container", "bg.elevated"):
            ratio = cl.contrast_ratio(token(tokens, f"color.text.{t}", mode), token(tokens, f"color.{bg}", mode))
            assert ratio >= 4.5, (mode, t, bg, round(ratio, 2))


def test_dark_categorical_is_visible_on_dark_page(tokens: dict) -> None:
    for colour in categorical(tokens, "dark"):
        assert cl.contrast_ratio(colour, token(tokens, "color.bg.page", "dark")) >= 4.5, colour


def test_figma_collection_has_two_modes(tokens: dict) -> None:
    doc = json.loads((ROOT / "design" / "figma" / "variables.figma.json").read_text(encoding="utf-8"))
    collection = doc["collections"][0]
    assert collection["modes"] == ["light", "dark"]
    assert len(collection["variables"]) == 104
    for variable in collection["variables"]:
        assert set(variable["valuesByMode"]) == {"light", "dark"}


def test_sequential_ramp_is_monotonic(tokens: dict) -> None:
    for mode in ("light", "dark"):
        lightness = [cl.hex_to_lab(token(tokens, f"color.chart.sequential.{i}", mode))[0] for i in range(1, 8)]
        steps = [b - a for a, b in zip(lightness, lightness[1:])]
        assert all(step < 0 for step in steps) or all(step > 0 for step in steps), (mode, lightness)


def test_diverging_midpoint_is_neutral(tokens: dict) -> None:
    for mode in ("light", "dark"):
        _, a, b = cl.hex_to_lab(token(tokens, "color.chart.diverging.5", mode))
        assert (a ** 2 + b ** 2) ** 0.5 <= 6.0, mode


def test_screenshots_show_all_eight_colours() -> None:
    from PIL import Image

    tokens = json.loads((ROOT / "tokens" / "tokens.json").read_text(encoding="utf-8"))
    cats = categorical(tokens, "light")
    for kind in ("deuteranopia", "protanopia"):
        with Image.open(ROOT / "docs" / "screenshots" / f"cvd-{kind}.png") as image:
            image = image.convert("RGB")
            width, height = image.size
            counts: dict[tuple[int, int, int], int] = {}
            for y in range(0, height, 3):
                for x in range(0, width, 3):
                    pixel = image.getpixel((x, y))
                    counts[pixel] = counts.get(pixel, 0) + 1
        for colour in cats:
            rgb = tuple(int(colour[i: i + 2], 16) for i in (1, 3, 5))
            assert counts.get(rgb, 0) + counts.get(tuple(int(cl.simulate_cvd(colour, kind)[i: i + 2], 16) for i in (1, 3, 5)), 0) > 100


def test_page_mocks_have_editable_text_layers() -> None:
    for mode in ("light", "dark"):
        tree = ET.parse(ROOT / "design" / "figma" / f"page-06-chart-{mode}.svg")
        texts = [node for node in tree.getroot().iter() if node.tag.endswith("text")]
        assert len(texts) >= 25
