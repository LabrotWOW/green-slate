"""Build the green variant of a Blender theme from a base colour snapshot.

Pure Python; imported by the add-on and by the offline preview/test scripts.
"""

from __future__ import annotations

try:  # pragma: no cover - exercised inside Blender
    from . import colors as C
    from . import rules as R
except ImportError:  # pragma: no cover - standalone runs
    import colors as C
    import rules as R

__all__ = ["build", "contrast_report"]


def _alpha(col) -> float:
    return float(col[3]) if len(col) > 3 else 1.0


def _with_alpha(rgb, alpha: float):
    return (*rgb[:3], alpha) if alpha < 1.0 else (*rgb[:3], 1.0)


def _effective_bg(out: dict, base: dict, bg_path: str, under: str | None):
    bg = out.get(bg_path)
    if bg is None:
        bg = tuple(base[bg_path])
    if _alpha(bg) < 0.999 and under:
        under_col = out.get(under) or tuple(base.get(under, (1.0, 1.0, 1.0)))
        return C.composite(bg, under_col)
    if _alpha(bg) < 0.999:
        return C.composite(bg, (1.0, 1.0, 1.0))
    return tuple(bg[:3])


def _ratio(out: dict, base: dict, fg_path: str, bg_path: str, under: str | None) -> float:
    fg = out.get(fg_path, tuple(base[fg_path]))
    bg = _effective_bg(out, base, bg_path, under)
    if _alpha(fg) < 0.999:
        fg = C.composite(fg, bg)
    return C.contrast_ratio(fg, bg)


def build(base: dict, intensity: float = 1.0, hue: float = R.TARGET_HUE):
    """Return ``(colours, contrast_report)`` for the given base snapshot.

    ``colours`` maps theme paths to new sRGB(A) tuples; paths that are not in
    the rule table are never present, so callers only assign what changed.
    """
    intensity = max(0.0, min(1.0, float(intensity)))
    out: dict[str, tuple] = {}

    for path, kind, chroma in R.ENTRIES:
        if path not in base:
            continue  # property missing in this Blender version
        src = tuple(base[path])
        if kind == "accent":
            L, c0, h0 = C.oklab_to_oklch(C.rgb_to_oklab(src))
            target_c = min(max(c0, 0.060), 0.115)
            out[path] = C.retint(src, hue, target_c, intensity)
        elif kind == "tint":
            out[path] = C.retint(src, hue, chroma, intensity)
        # "keep" is intentionally absent

    report = _enforce_contrast(out, base)
    return out, report


def _enforce_contrast(out: dict, base: dict):
    report = []
    for fg_path, bg_path, ideal, under in R.CONTRAST_PAIRS:
        if fg_path not in base or bg_path not in base:
            continue
        if under is not None and under not in base and under not in out:
            under = None
        fg = out.get(fg_path, tuple(base[fg_path]))
        before = _ratio(base, base, fg_path, bg_path, under)
        required = max(2.0, min(before, ideal) - 0.08)

        adjusted = False
        if bg_path in out:
            bg = out[bg_path]
            alpha = _alpha(bg)
            for _ in range(80):
                if _ratio(out, base, fg_path, bg_path, under) >= required:
                    break
                eff = _effective_bg(out, base, bg_path, under)
                # Push the background away from the text luminance so the ratio grows.
                step = -0.004 if C.relative_luminance(eff) < C.relative_luminance(fg) else 0.004
                L, cch, hh = C.oklab_to_oklch(C.rgb_to_oklab(bg))
                bg = _with_alpha(C.oklch_to_srgb(L + step, cch, hh), alpha)
                out[bg_path] = bg
                adjusted = True
            if not adjusted:
                # Rounding may still leave a hair below; verify current value.
                pass

        after = _ratio(out, base, fg_path, bg_path, under)
        report.append({
            "fg": fg_path,
            "bg": bg_path,
            "before": before,
            "after": after,
            "required": required,
            "ideal": ideal,
            "adjusted": adjusted,
            "ok": after >= required - 1e-6,
        })
    return report


def contrast_report(out: dict, base: dict):
    """Re-evaluate the report for an already built palette (e.g. after assign)."""
    report = []
    for fg_path, bg_path, ideal, under in R.CONTRAST_PAIRS:
        if fg_path not in base or bg_path not in base:
            continue
        if under is not None and under not in base and under not in out:
            under = None
        before = _ratio(base, base, fg_path, bg_path, under)
        after = _ratio(out, base, fg_path, bg_path, under)
        report.append({
            "fg": fg_path,
            "bg": bg_path,
            "before": before,
            "after": after,
            "required": max(2.0, min(before, ideal) - 0.08),
            "ideal": ideal,
            "adjusted": True,
            "ok": after >= max(2.0, min(before, ideal) - 0.08) - 1e-6,
        })
    return report
