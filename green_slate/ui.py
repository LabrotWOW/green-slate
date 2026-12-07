"""Operators, add-on preferences and the sidebar panel."""

from __future__ import annotations

import json

import bpy

try:  # inside the add-on package
    from . import core, rules, transform
except ImportError:  # pragma: no cover - test imports
    import core
    import rules
    import transform

PACKAGE = __package__


def _prefs(context) -> "GreenSlatePreferences":
    return context.preferences.addons[PACKAGE].preferences


def _summarise(report) -> str:
    if not report:
        return "No contrast checks available for this theme."
    worst = min(row["after"] for row in report)
    nudged = sum(1 for row in report if row["adjusted"])
    failures = sum(1 for row in report if not row["ok"])
    text = f"Contrast kept: {len(report)} checks, lowest {worst:.2f}:1"
    if nudged:
        text += f", {nudged} background(s) nudged"
    if failures:
        text += f", {failures} below target"
    return text


def _reapply(self, context):
    if not self.applied:
        return
    try:
        bpy.ops.greenslate.apply()
    except RuntimeError:  # operator not available yet (registration order)
        pass


class GreenSlatePreferences(bpy.types.AddonPreferences):
    bl_idname = PACKAGE

    intensity: bpy.props.FloatProperty(
        name="Strength",
        description="How strongly the neutral colours lean towards green",
        default=1.0,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=_reapply,
    )
    hue: bpy.props.FloatProperty(
        name="Green Hue",
        description="Hue of the accent green in degrees (130 mint, 150 emerald, 170 teal)",
        default=rules.TARGET_HUE,
        min=110.0,
        max=190.0,
        precision=1,
        update=_reapply,
    )
    applied: bpy.props.BoolProperty(default=False, options={"HIDDEN"})
    report_text: bpy.props.StringProperty(default="", options={"HIDDEN"})
    backup_json: bpy.props.StringProperty(default="", options={"HIDDEN"})

    def backup(self) -> dict | None:
        if not self.backup_json:
            return None
        return {path: tuple(value) for path, value in json.loads(self.backup_json).items()}

    def set_backup(self, colours: dict) -> None:
        self.backup_json = json.dumps({path: list(value) for path, value in colours.items()})

    def clear_backup(self) -> None:
        self.backup_json = ""

    def draw(self, context):
        layout = self.layout
        theme = core.active_theme()

        box = layout.box()
        box.label(text=f"Active theme: {core.theme_label(theme)}", icon="COLOR")
        box.label(text="Viewport, render and node colours are never touched.", icon="INFO")

        col = box.column(align=True)
        col.prop(self, "intensity", slider=True)
        col.prop(self, "hue")

        row = box.row(align=True)
        row.scale_y = 1.35
        row.operator("greenslate.apply", icon="COLOR")
        row.operator("greenslate.restore", icon="LOOP_BACK")

        if self.report_text:
            box.label(text=self.report_text, icon="CHECKMARK")

        if self.applied:
            box.operator("greenslate.save_preset", icon="FILE_TICK")

        note = box.column(align=True)
        note.label(text="Colours live in memory until you save preferences:", icon="BLANK1")
        note.label(text="File ▸ Save Preferences keeps them after restart.", icon="BLANK1")

        extra = layout.box()
        extra.label(text="Turn it into a permanent theme", icon="PRESET")
        extra.label(text="Save Theme Preset writes an interface_theme XML and makes it the active theme.")
        extra.label(text="Restore Original Colours always returns to the colours from the first Apply.")

        if not self.applied:
            layout.label(text="Nothing applied yet.", icon="DOT")


class GREENSLATE_OT_apply(bpy.types.Operator):
    bl_idname = "greenslate.apply"
    bl_label = "Apply Green Slate"
    bl_description = "Recolour the active theme into green, grey and black accents"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.preferences is not None and PACKAGE in context.preferences.addons

    def execute(self, context):
        prefs = _prefs(context)
        theme = core.active_theme()

        backup = prefs.backup()
        if backup is None:
            backup = core.snapshot(theme)
            prefs.set_backup(backup)

        colours, report = transform.build(backup, prefs.intensity, prefs.hue)
        written = core.apply(colours)
        prefs.applied = True
        prefs.report_text = _summarise(report)
        self.report(
            {"INFO"},
            f"Green Slate applied to “{core.theme_label(theme)}” ({written} colours)",
        )
        return {"FINISHED"}


class GREENSLATE_OT_restore(bpy.types.Operator):
    bl_idname = "greenslate.restore"
    bl_label = "Restore Original Colours"
    bl_description = "Put the colours from the first Apply back"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.preferences is not None and PACKAGE in context.preferences.addons

    def execute(self, context):
        prefs = _prefs(context)
        backup = prefs.backup()
        if not backup:
            self.report({"WARNING"}, "There is no backup yet; apply the theme first")
            return {"CANCELLED"}
        written = core.apply(backup)
        prefs.applied = False
        prefs.report_text = ""
        self.report({"INFO"}, f"Original colours restored ({written} colours)")
        return {"FINISHED"}


class GREENSLATE_OT_save_preset(bpy.types.Operator):
    bl_idname = "greenslate.save_preset"
    bl_label = "Save Theme Preset"
    bl_description = (
        "Save the current colours as an interface_theme preset so the theme "
        "survives restarts even without saving preferences"
    )
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return context.preferences is not None and PACKAGE in context.preferences.addons

    def execute(self, context):
        prefs = _prefs(context)
        if not prefs.applied:
            self.report({"WARNING"}, "Apply Green Slate before saving a preset")
            return {"CANCELLED"}

        name = core.PRESET_NAME
        try:
            if core.delete_preset(name):
                self.report({"INFO"}, f"Replacing the previous “{name}” preset")
            bpy.ops.wm.interface_theme_preset_add(name=name)
        except Exception as exc:  # noqa: BLE001 - report Blender errors to the user
            self.report({"ERROR"}, f"Could not save theme preset: {exc}")
            return {"CANCELLED"}

        theme = core.active_theme()
        theme.filepath = str(core.preset_file(name))
        self.report({"INFO"}, f"Saved theme preset “{name}”")
        return {"FINISHED"}


class GREENSLATE_OT_help(bpy.types.Operator):
    bl_idname = "greenslate.help"
    bl_label = "Green Slate Help"
    bl_description = "How Green Slate works and how to keep the colours"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        self.report(
            {"INFO"},
            "Apply tints the active theme in memory. Save Preferences (File menu) "
            "keeps it; Save Theme Preset makes it a permanent theme entry. "
            "Restore Original Colours reverts to the snapshot taken on first Apply.",
        )
        return {"FINISHED"}


class VIEW3D_PT_greenslate(bpy.types.Panel):
    bl_label = "Green Slate"
    bl_idname = "VIEW3D_PT_greenslate"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Green Slate"

    def draw_header(self, context):
        self.layout.label(icon="COLOR")

    def draw(self, context):
        layout = self.layout
        prefs = _prefs(context)
        layout.label(text=f"Theme: {core.theme_label()}")
        row = layout.row(align=True)
        row.scale_y = 1.25
        row.operator("greenslate.apply", icon="COLOR")
        row.operator("greenslate.restore", icon="LOOP_BACK")
        layout.prop(prefs, "intensity", text="Green", slider=True)
        if prefs.report_text:
            col = layout.column(align=True)
            col.label(text=prefs.report_text, icon="CHECKMARK")
        layout.operator("greenslate.save_preset", icon="FILE_TICK")
        layout.label(text="Preferences ▸ Add-ons ▸ Green Slate for details", icon="PREFERENCES")


CLASSES = (
    GreenSlatePreferences,
    GREENSLATE_OT_apply,
    GREENSLATE_OT_restore,
    GREENSLATE_OT_save_preset,
    GREENSLATE_OT_help,
    VIEW3D_PT_greenslate,
)
