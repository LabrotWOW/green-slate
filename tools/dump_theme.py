"""Introspect the Blender 5.3 theme API and dump every theme property/value.

Run:  blender --background --factory-startup --python tools/dump_theme.py
Outputs tools/theme_dump.json and tools/theme_flat.txt plus API facts on stdout.
"""
import json
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "theme_dump.json")
OUT_TXT = os.path.join(HERE, "theme_flat.txt")


def rna_value(p, value):
    try:
        if p.type in {'FLOAT', 'INT'} and getattr(p, "array_length", 0) > 0:
            return [round(float(c), 6) for c in value]
        if p.type == 'FLOAT':
            return round(float(value), 6)
        if p.type in {'INT', 'BOOLEAN', 'ENUM'}:
            return value
        if p.type == 'STRING':
            return value
        return repr(value)
    except Exception as exc:  # noqa: BLE001
        return f"<error {exc}>"


def dump(struct, prefix, out):
    for p in struct.bl_rna.properties:
        if p.identifier == "rna_type":
            continue
        name = prefix + p.identifier
        try:
            value = getattr(struct, p.identifier)
        except Exception as exc:  # noqa: BLE001
            out[name] = {"type": p.type, "error": str(exc)}
            continue
        if p.type == 'POINTER' and value is not None and hasattr(value, "bl_rna"):
            dump(value, name + ".", out)
        elif p.type == 'COLLECTION':
            out[name] = {"type": "COLLECTION", "len": len(value)}
        else:
            entry = {"type": p.type, "subtype": p.subtype, "value": rna_value(p, value)}
            if p.type == 'ENUM':
                entry["items"] = [i.identifier for i in p.enum_items]
            out[name] = entry


def main():
    prefs = bpy.context.preferences
    themes = prefs.themes
    print("MARKER_BEGIN")
    print("blender", bpy.app.version_string, "api", bpy.app.version)
    print("themes_len", len(themes), "names", [t.name for t in themes])
    print("theme0", themes[0].name, "filepath", themes[0].filepath)
    print("prefs_theme_props", [p.identifier for p in prefs.bl_rna.properties if "theme" in p.identifier.lower()])
    print("ops_preferences", [o for o in dir(bpy.ops.preferences) if "theme" in o.lower()])
    print("ops_wm", [o for o in dir(bpy.ops.wm) if "theme" in o.lower()])
    print("ops_script", [o for o in dir(bpy.ops.script) if "preset" in o.lower()])
    print("preset_paths", bpy.utils.script_paths())
    print("user_resource", bpy.utils.resource_path("USER"))

    t = themes[0]
    out = {"blender": bpy.app.version_string, "theme": t.name}
    dump(t, "", out)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)

    lines = []
    for key in sorted(out):
        entry = out[key]
        if not isinstance(entry, dict):
            continue
        if "value" in entry:
            val = entry["value"]
            if isinstance(val, list):
                val = ",".join(f"{c:g}" for c in val)
            lines.append(f"{key} = {val}")
        elif "error" in entry:
            lines.append(f"{key} = <error {entry['error']}>")
    with open(OUT_TXT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    ui = t.user_interface
    print("widgets", [p.identifier for p in ui.bl_rna.properties if p.identifier.startswith("wcol_")])
    print("widget_fields", [p.identifier for p in ui.wcol_regular.bl_rna.properties])
    print("ui_color_props", [p.identifier for p in ui.bl_rna.properties
                             if p.type == 'FLOAT' and p.array_length == 4])
    print("lines", len(lines))
    print("MARKER_END")


main()
