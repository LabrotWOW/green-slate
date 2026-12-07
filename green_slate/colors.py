"""Colour math used by the Green Slate theme builder.

Pure Python (no ``bpy``), so it can be tested outside Blender.

Colours are sRGB triples/quads in the 0..1 range, exactly as Blender stores
theme values.  The transform works in OKLab/OKLCh: it keeps perceptual
lightness ``L`` and replaces/undertones hue and chroma, which keeps WCAG
contrast essentially identical while giving greys a green cast.
"""

from __future__ import annotations

import math

__all__ = [
    "srgb_to_linear",
    "linear_to_srgb",
    "rgb_to_oklab",
    "oklab_to_oklch",
    "oklch_to_srgb",
    "retint",
    "relative_luminance",
    "contrast_ratio",
    "composite",
    "to_hex",
    "lerp_hue",
]

_EPS = 1e-6


# ---------------------------------------------------------------------------
# sRGB <-> linear
# ---------------------------------------------------------------------------

def srgb_to_linear(c: float) -> float:
    c = min(1.0, max(0.0, c))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055


# ---------------------------------------------------------------------------
# OKLab (Bjorn Ottosson) and OKLCh
# ---------------------------------------------------------------------------

def _linear_to_oklab(r: float, g: float, b: float):
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_ = math.copysign(abs(l) ** (1.0 / 3.0), l)
    m_ = math.copysign(abs(m) ** (1.0 / 3.0), m)
    s_ = math.copysign(abs(s) ** (1.0 / 3.0), s)
    return (
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    )


def _oklab_to_linear(L: float, a: float, b: float):
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l = l_ * l_ * l_
    m = m_ * m_ * m_
    s = s_ * s_ * s_
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def rgb_to_oklab(rgb) -> tuple[float, float, float]:
    """sRGB triple -> OKLab."""
    r, g, b = (srgb_to_linear(c) for c in rgb[:3])
    return _linear_to_oklab(r, g, b)


def oklab_to_oklch(lab) -> tuple[float, float, float]:
    L, a, b = lab
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a)) % 360.0
    return L, C, h


def _in_gamut(rgb_lin) -> bool:
    return all(-1e-4 <= c <= 1.0001 for c in rgb_lin)


def oklch_to_srgb(L: float, C: float, h_deg: float) -> tuple[float, float, float]:
    """OKLCh -> sRGB, reducing chroma until the colour fits the sRGB gamut."""
    L = min(1.0, max(0.0, L))
    C = max(0.0, C)
    rad = math.radians(h_deg)
    ca, cb = math.cos(rad), math.sin(rad)
    lin = _oklab_to_linear(L, C * ca, C * cb)
    if not _in_gamut(lin):
        lo, hi = 0.0, C
        for _ in range(24):
            mid = (lo + hi) * 0.5
            lin = _oklab_to_linear(L, mid * ca, mid * cb)
            if _in_gamut(lin):
                lo = mid
            else:
                hi = mid
        lin = _oklab_to_linear(L, lo * ca, lo * cb)
    return tuple(linear_to_srgb(c) for c in lin)


def lerp_hue(h0: float, h1: float, t: float) -> float:
    d = ((h1 - h0 + 180.0) % 360.0) - 180.0
    return (h0 + d * t) % 360.0


def retint(rgba, hue: float, chroma: float, mix: float = 1.0):
    """Recolour towards ``hue`` with ``chroma`` scaled by ``mix``, keeping OKLab L.

    ``mix=1`` gives the full palette colour, ``mix=0`` a neutral grey of the
    same lightness (the green strength slider in the UI).
    """
    L, _, _ = rgb_to_oklab(rgba)
    mix = max(0.0, float(mix))
    out = oklch_to_srgb(L, max(0.0, float(chroma)) * mix, hue)
    if len(rgba) > 3:
        return (*out, tuple(rgba)[3])
    return tuple(out)


# ---------------------------------------------------------------------------
# Contrast / compositing
# ---------------------------------------------------------------------------

def relative_luminance(rgb) -> float:
    r, g, b = (srgb_to_linear(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg) -> float:
    y1 = relative_luminance(fg)
    y2 = relative_luminance(bg)
    if y1 < y2:
        y1, y2 = y2, y1
    return (y1 + 0.05) / (y2 + 0.05)


def composite(fg, bg):
    """Alpha-over in linear light (matches how Blender blends UI colours)."""
    a = fg[3] if len(fg) > 3 else 1.0
    if a >= 1.0:
        return tuple(fg[:3])
    lin_fg = [srgb_to_linear(c) for c in fg[:3]]
    lin_bg = [srgb_to_linear(c) for c in bg[:3]]
    mixed = [f * a + b * (1.0 - a) for f, b in zip(lin_fg, lin_bg)]
    return tuple(linear_to_srgb(c) for c in mixed)


def to_hex(rgb) -> str:
    return "#" + "".join(f"{round(min(1.0, max(0.0, c)) * 255):02X}" for c in rgb[:3])
