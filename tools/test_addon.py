"""Headless functional test for the Green Slate add-on (run inside Blender)."""
from __future__ import annotations

import sys
from pathlib import Path

import bpy

ROOT = Path(r"C:\DHA\Blender Green")

bpy.ops.preferences.addon_enable(module="green_slate")
import green_slate  # noqa: E402
from green_slate import colors, core, rules, transform  # noqa: E402

prefs = bpy.context.preferences.addons["green_slate"].preferences
PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(f"{name} {detail}".strip())
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""))


def read(path):
    node, attr = core._target(core.active_theme(), path)
    return tuple(getattr(node, attr))


def q(v):
    # Blender stores theme colours in 8-bit channels; compare at that precision.
    return round(float(v) * 255.0)


def same(a, b):
    return len(a) == len(b) and all(q(x) == q(y) for x, y in zip(a, b))


base = core.snapshot()
check("snapshot size", len(base) > 400, str(len(base)))

theme = core.active_theme()
viewport_before = tuple(theme.view_3d.space.text)
node_back_before = tuple(theme.node_editor.space.back)

bpy.ops.greenslate.apply()
check("prefs.applied", prefs.applied)
check("backup stored", prefs.backup() is not None and len(prefs.backup()) == len(base))

expected, report = transform.build(base, 1.0, rules.TARGET_HUE)
check("apply wrote accent", same(read("user_interface.wcol_regular.inner_sel"), expected["user_interface.wcol_regular.inner_sel"]),
      f"applied {colors.to_hex(read('user_interface.wcol_regular.inner_sel'))} expected {colors.to_hex(expected['user_interface.wcol_regular.inner_sel'])}")
check("viewport untouched", tuple(theme.view_3d.space.text) == viewport_before)
check("node back untouched", tuple(theme.node_editor.space.back) == node_back_before)
check("report ok", all(row["ok"] for row in report), f"min {min(r['after'] for r in report):.2f}")

acc = read("user_interface.wcol_regular.inner_sel")
bpy.ops.greenslate.apply()
check("second apply is stable", same(read("user_interface.wcol_regular.inner_sel"), acc), colors.to_hex(acc))

bpy.ops.greenslate.save_preset()
check("preset file written", core.preset_exists(), str(core.preset_file()))
check("theme points at preset", Path(theme.filepath) == core.preset_file(), theme.filepath)
check("theme label", core.theme_label(theme) == core.PRESET_NAME, core.theme_label(theme))

bpy.ops.greenslate.restore()
check("prefs.applied false", not prefs.applied)
diffs = [p for p, v in base.items() if not same(read(p), v)]
check("restore exact", not diffs, f"{len(diffs)} diffs")

bpy.ops.greenslate.apply()
prefs.intensity = 0.5
half, _ = transform.build(base, 0.5, rules.TARGET_HUE)
check("strength slider reapplies",
      same(read("user_interface.wcol_regular.inner_sel"), half["user_interface.wcol_regular.inner_sel"]),
      f"applied {colors.to_hex(read('user_interface.wcol_regular.inner_sel'))} expected {colors.to_hex(expected['user_interface.wcol_regular.inner_sel'])}")

prefs.hue = 165.0
warm, _ = transform.build(base, 0.5, 165.0)
check("hue slider reapplies",
      same(read("user_interface.wcol_regular.inner_sel"), warm["user_interface.wcol_regular.inner_sel"]),
      f"applied {colors.to_hex(read('user_interface.wcol_regular.inner_sel'))} expected {colors.to_hex(expected['user_interface.wcol_regular.inner_sel'])}")

bpy.ops.preferences.addon_disable(module="green_slate")
check("unregister ok", "green_slate" not in bpy.context.preferences.addons)

print(f"\nRESULT: {len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print("FAILURES:")
    for item in FAIL:
        print("  -", item)
    raise SystemExit(1)





