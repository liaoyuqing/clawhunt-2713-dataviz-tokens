"""Colour maths used by every generator and checker in this repository.

Pure standard library (no numpy, no colour-science package) so the checks run
on a bare Python 3.11 install.  Everything is deterministic: same input hex ->
same Lab / same CIEDE2000 / same simulated hex.

References
  * sRGB <-> XYZ (D65, IEC 61966-2-1) and CIE 1976 L*a*b*.
  * CIEDE2000: Sharma, Wu & Dalal, "The CIEDE2000 color-difference formula",
    CR&A 30(1), 2005 - the implementation detail notes are followed exactly
    (including the hue-average branch and the RT rotation term).
  * Colour-vision-deficiency simulation: Machado, Oliveira & Fernandes,
    "A physiologically-based model for simulation of color vision deficiency",
    IEEE TVCG 15(6), 2009 - severity 1.0 matrices applied in linear RGB.
  * Contrast: WCAG 2.2 relative luminance / contrast ratio.
"""

from __future__ import annotations

import math

# ---------------------------------------------------------------- sRGB / hex


def parse_hex(value: str) -> tuple[int, int, int]:
    """``"#1A2B3C"`` or ``"1a2b3c"`` -> (26, 43, 60)."""
    s = value.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        raise ValueError(f"not a 6-digit hex colour: {value!r}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def to_hex(rgb: tuple[float, float, float]) -> str:
    """Float 0-255 triple -> uppercase ``#RRGGBB``."""
    out = []
    for channel in rgb:
        out.append(max(0, min(255, int(round(channel)))))
    return "#" + "".join(f"{c:02X}" for c in out)


def _srgb_to_linear(channel: float) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(value: float) -> float:
    v = max(0.0, min(1.0, value))
    return 12.92 * v if v <= 0.0031308 else 1.055 * (v ** (1 / 2.4)) - 0.055


def hex_to_linear_rgb(value: str) -> tuple[float, float, float]:
    r, g, b = parse_hex(value)
    return (_srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b))


def linear_rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return to_hex(tuple(_linear_to_srgb(c) * 255 for c in rgb))

# ---------------------------------------------------------------- Lab / D65

_M_RGB_XYZ = (
    (0.4124564, 0.3575761, 0.1804375),
    (0.2126729, 0.7151522, 0.0721750),
    (0.0193339, 0.1191920, 0.9503041),
)

_WHITE_D65 = (0.95047, 1.0, 1.08883)


def hex_to_xyz(value: str) -> tuple[float, float, float]:
    linear = hex_to_linear_rgb(value)
    return (
        sum(_M_RGB_XYZ[0][i] * linear[i] for i in range(3)),
        sum(_M_RGB_XYZ[1][i] * linear[i] for i in range(3)),
        sum(_M_RGB_XYZ[2][i] * linear[i] for i in range(3)),
    )


def _f(t: float) -> float:
    delta = 6 / 29
    return t ** (1 / 3) if t > delta ** 3 else t / (3 * delta ** 2) + 4 / 29


def xyz_to_lab(xyz: tuple[float, float, float]) -> tuple[float, float, float]:
    fx, fy, fz = (_f(xyz[i] / _WHITE_D65[i]) for i in range(3))
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def hex_to_lab(value: str) -> tuple[float, float, float]:
    return xyz_to_lab(hex_to_xyz(value))


def lab_to_xyz(lab: tuple[float, float, float]) -> tuple[float, float, float]:
    lightness, a, b = lab
    fy = (lightness + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200

    def finv(t: float) -> float:
        delta = 6 / 29
        return t ** 3 if t > delta else 3 * delta ** 2 * (t - 4 / 29)

    return (finv(fx) * _WHITE_D65[0], finv(fy) * _WHITE_D65[1], finv(fz) * _WHITE_D65[2])


def xyz_to_linear_rgb(xyz: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = xyz
    return (
        3.2404542 * x - 1.5371385 * y - 0.4985314 * z,
        -0.9692660 * x + 1.8760108 * y + 0.0415560 * z,
        0.0556434 * x - 0.2040259 * y + 1.0572252 * z,
    )


def lab_to_hex(lab: tuple[float, float, float]) -> str:
    return linear_rgb_to_hex(xyz_to_linear_rgb(lab_to_xyz(lab)))

# ---------------------------------------------------------------- CIEDE2000


def delta_e2000(lab1: tuple[float, float, float], lab2: tuple[float, float, float]) -> float:
    """CIEDE2000 colour difference (kL = kC = kH = 1)."""
    l1, a1, b1 = lab1
    l2, a2, b2 = lab2
    c1 = math.hypot(a1, b1)
    c2 = math.hypot(a2, b2)
    c_bar = (c1 + c2) / 2
    g = 0.5 * (1 - math.sqrt(c_bar ** 7 / (c_bar ** 7 + 25 ** 7)))
    a1p = (1 + g) * a1
    a2p = (1 + g) * a2
    c1p = math.hypot(a1p, b1)
    c2p = math.hypot(a2p, b2)

    def hue(a: float, b: float) -> float:
        if a == 0 and b == 0:
            return 0.0
        return math.degrees(math.atan2(b, a)) % 360

    h1p = hue(a1p, b1)
    h2p = hue(a2p, b2)

    d_l = l2 - l1
    d_c = c2p - c1p
    if c1p * c2p == 0:
        d_h = 0.0
    elif abs(h2p - h1p) <= 180:
        d_h = h2p - h1p
    elif h2p - h1p > 180:
        d_h = h2p - h1p - 360
    else:
        d_h = h2p - h1p + 360
    d_hp = 2 * math.sqrt(c1p * c2p) * math.sin(math.radians(d_h / 2))

    l_bar = (l1 + l2) / 2
    c_barp = (c1p + c2p) / 2
    if c1p * c2p == 0:
        h_barp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        h_barp = (h1p + h2p) / 2
    elif h1p + h2p < 360:
        h_barp = (h1p + h2p + 360) / 2
    else:
        h_barp = (h1p + h2p - 360) / 2

    t = (
        1
        - 0.17 * math.cos(math.radians(h_barp - 30))
        + 0.24 * math.cos(math.radians(2 * h_barp))
        + 0.32 * math.cos(math.radians(3 * h_barp + 6))
        - 0.20 * math.cos(math.radians(4 * h_barp - 63))
    )
    d_theta = 30 * math.exp(-(((h_barp - 275) / 25) ** 2))
    r_c = 2 * math.sqrt(c_barp ** 7 / (c_barp ** 7 + 25 ** 7))
    s_l = 1 + (0.015 * (l_bar - 50) ** 2) / math.sqrt(20 + (l_bar - 50) ** 2)
    s_c = 1 + 0.045 * c_barp
    s_h = 1 + 0.015 * c_barp * t
    r_t = -math.sin(math.radians(2 * d_theta)) * r_c
    return math.sqrt(
        (d_l / s_l) ** 2
        + (d_c / s_c) ** 2
        + (d_hp / s_h) ** 2
        + r_t * (d_c / s_c) * (d_hp / s_h)
    )


def delta_e2000_hex(hex1: str, hex2: str) -> float:
    return delta_e2000(hex_to_lab(hex1), hex_to_lab(hex2))

# ---------------------------------------------------------------- CVD (Machado 2009)

_MACHADO = {
    "protanopia": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deuteranopia": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
}

CVD_TYPES = ("deuteranopia", "protanopia")


def simulate_cvd(value: str, kind: str) -> str:
    """Simulate dichromatic vision at severity 1.0 (linear-RGB matrices)."""
    if kind not in _MACHADO:
        raise ValueError(f"unsupported CVD kind: {kind!r}")
    matrix = _MACHADO[kind]
    linear = hex_to_linear_rgb(value)
    out = tuple(
        max(0.0, min(1.0, sum(matrix[row][col] * linear[col] for col in range(3))))
        for row in range(3)
    )
    return linear_rgb_to_hex(out)

# ---------------------------------------------------------------- WCAG contrast


def relative_luminance(value: str) -> float:
    r, g, b = hex_to_linear_rgb(value)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float:
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)

# ---------------------------------------------------------------- ramp helpers


def lab_lerp(start: tuple[float, float, float], end: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return tuple(start[i] + (end[i] - start[i]) * t for i in range(3))


def mix_hex(start: str, end: str, t: float) -> str:
    """Interpolate in Lab (perceptually even-ish) and return a hex string."""
    return lab_to_hex(lab_lerp(hex_to_lab(start), hex_to_lab(end), t))


def ramp(start: str, end: str, steps: int) -> list[str]:
    """``steps`` colours from ``start`` to ``end`` inclusive, evenly spaced in Lab."""
    if steps < 2:
        raise ValueError("need at least 2 steps")
    return [mix_hex(start, end, i / (steps - 1)) for i in range(steps)]
