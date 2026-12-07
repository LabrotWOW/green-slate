"""Blender-side plumbing: reading, writing and snapshotting theme colours.

Kept free of UI code so it can be unit-tested from ``blender --background``.
"""

from __future__ import annotations

from pathlib import Path

import bpy

try:  # inside the add-on package
    from . import rules, transform
except ImportError:  # pragma: no cover - test imports
    import rules
    import transform

PRESET_NAME = "Green Slate"
PRESET_DIR = Path(bpy.utils.user_resource("SCRIPTS")) / "presets" / "interface_theme"

_SKIP = {"rna_type", "name", "filepath"}


def active_theme():
    """The theme the user is currently editing (the first entry is the active one)."""
    return bpy.context.preferences.themes[0]


def _iter_colours(node, prefix: str = ""):
    for prop in node.bl_rna.properties:
        ident = prop.identifier
        if ident in _SKIP:
            continue
        try:
            value = getattr(node, ident)
        except (AttributeError, ReferenceError):
            continue
        ptype = getattr(prop, "type", "")
        if ptype == "POINTER":
            yield from _iter_colours(value, f"{prefix}{ident}.")
        elif ptype in {"FLOAT", "INT"} and hasattr(value, "__len__") and len(value) in (3, 4):
            yield f"{prefix}{ident}", tuple(float(v) for v in value)
        elif ptype == "COLLECTION":
            continue


def snapshot(theme=None) -> dict[str, tuple]:
    """All colour properties of a theme as ``path -> (r, g, b, a)``."""
    theme = theme or active_theme()
    return dict(_iter_colours(theme))


def _target(theme, path: str):
    parts = path.split(".")
    node = theme
    for part in parts[:-1]:
        node = getattr(node, part)
    return node, parts[-1]


def apply(palette: dict[str, tuple]) -> int:
    """Write a ``path -> colour`` mapping into the active theme, return write count."""
    theme = active_theme()
    written = 0
    for path, colour in palette.items():
        node, attr = _target(theme, path)
        current = getattr(node, attr)
        if hasattr(current, "foreach_set"):
            current.foreach_set(colour)
        else:
            setattr(node, attr, tuple(colour))
        written += 1
    return written


def theme_label(theme=None) -> str:
    """Human readable name of the active theme, mirroring the preferences UI."""
    theme = theme or active_theme()
    filepath = theme.filepath
    if filepath:
        return bpy.path.display_name(Path(filepath).stem)
    return theme.name or "Default"


def palette(base=None, intensity: float = 1.0, hue: float = rules.TARGET_HUE):
    """Convenience wrapper returning ``(new_colours, contrast_report)``."""
    base = base if base is not None else snapshot()
    return transform.build(base, intensity=intensity, hue=hue)


def preset_file(name: str = PRESET_NAME) -> Path:
    # Blender sanitises preset names into file names (spaces -> underscores).
    safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)
    return PRESET_DIR / f"{safe}.xml"


def preset_exists(name: str = PRESET_NAME) -> bool:
    return preset_file(name).is_file()


def delete_preset(name: str = PRESET_NAME) -> bool:
    """Remove a preset we created earlier (only our own name is ever touched)."""
    path = preset_file(name)
    if not path.is_file():
        return False
    path.unlink()
    return True
