"""Declarative map of which Blender theme colours the add-on touches.

Paths are relative to ``bpy.context.preferences.themes[0]``.

Roles
-----
``accent``  keep lightness, rotate hue to green, keep the original chroma
            (so selections stay as "loud" as Blender's blue ones).
``tint``    keep lightness, rotate hue to green, move chroma to an explicit
            value (greys get a faint green cast, dark chrome a deeper one).
``keep``    not listed -> never touched.

Everything not listed here (viewport background, node canvas, axis colours,
keyframe/state colours, text colours, gizmos) stays exactly as it was.
"""

from __future__ import annotations

TARGET_HUE = 150.0

# Faint green cast for large surfaces, stronger for small chrome details.
ROLE_CHROMA = {
    "neutral": 0.013,        # widget bodies, status bar, editor headers
    "neutral_strong": 0.024, # scrollbar handles (small, need to read as green)
    "deep": 0.018,           # menus, tooltips, top bar (near-black green)
    "header": 0.016,         # editor header strips
    "panel_header": 0.019,   # properties / preferences panel headers
    "panel_back": 0.014,
    "soft": 0.070,           # active-widget outline (green cue)
    "tab": 0.050,            # active tab background
    "overlay": 0.034,        # translucent hover overlays (pull-down)
}

ENTRIES: list[tuple[str, str, float]] = []


def _add(path: str, kind: str, chroma: float = 0.0) -> None:
    ENTRIES.append((path, kind, chroma))


def _tint(path: str, role: str) -> None:
    _add(path, "tint", ROLE_CHROMA[role])


def _accent(path: str) -> None:
    _add(path, "accent")


# --- widgets ---------------------------------------------------------------
_WIDGETS = {
    "wcol_regular": {"inner": "neutral", "outline": "neutral",
                     "inner_sel": "accent", "outline_sel": "soft"},
    "wcol_tool": {"inner": "neutral", "inner_sel": "accent", "outline_sel": "soft"},
    "wcol_toolbar_item": {"inner": "neutral", "inner_sel": "accent", "outline_sel": "soft"},
    "wcol_radio": {"inner": "neutral", "inner_sel": "accent", "outline_sel": "soft"},
    "wcol_text": {"inner": "neutral", "inner_sel": "neutral", "outline_sel": "soft"},
    "wcol_option": {"inner": "neutral", "inner_sel": "accent", "outline_sel": "soft"},
    "wcol_toggle": {"inner": "neutral", "inner_sel": "accent", "outline_sel": "soft"},
    "wcol_num": {"inner": "neutral", "inner_sel": "neutral",
                 "item": "accent", "outline_sel": "soft"},
    "wcol_numslider": {"inner": "neutral", "inner_sel": "neutral",
                       "item": "accent", "outline_sel": "soft"},
    "wcol_box": {"inner": "neutral", "inner_sel": "neutral", "outline_sel": "soft"},
    "wcol_menu": {"inner": "neutral", "inner_sel": "accent",
                  "outline": "neutral", "outline_sel": "soft"},
    "wcol_pulldown": {"inner_sel": "overlay"},
    "wcol_menu_back": {"inner": "deep", "inner_sel": "accent",
                       "outline": "deep", "outline_sel": "deep"},
    "wcol_pie_menu": {"inner": "deep", "inner_sel": "accent",
                      "outline": "deep", "outline_sel": "deep"},
    "wcol_tooltip": {"inner": "deep", "inner_sel": "accent",
                     "outline": "deep", "outline_sel": "deep"},
    "wcol_menu_item": {"inner_sel": "accent"},
    "wcol_scroll": {"item": "neutral_strong", "outline": "neutral"},
    "wcol_progress": {"inner": "neutral", "inner_sel": "accent", "item": "accent",
                      "outline": "neutral", "outline_sel": "soft"},
    "wcol_list_item": {"inner_sel": "accent", "outline_sel": "soft"},
    "wcol_tab": {"inner": "neutral", "inner_sel": "tab", "outline": "neutral"},
}

for _widget, _fields in _WIDGETS.items():
    for _field, _role in _fields.items():
        _path = f"user_interface.{_widget}.{_field}"
        if _role == "accent":
            _accent(_path)
        elif _role == "keep":
            continue
        else:
            _tint(_path, _role)

# --- panels / general UI ---------------------------------------------------
for _name, _role in {
    "panel_header": "panel_header",
    "panel_back": "panel_back",
}.items():
    _tint(f"user_interface.{_name}", _role)

_tint("user_interface.panel_outline", "panel_back")
_tint("user_interface.editor_border", "deep")
_tint("user_interface.editor_outline_active", "tab")
_accent("user_interface.panel_active")
_accent("user_interface.widget_text_cursor")
_accent("user_interface.link")

# --- top bar / status bar / editor headers ---------------------------------
_tint("topbar.space.back", "deep")
_tint("topbar.space.header", "deep")
_tint("statusbar.space.back", "neutral")
_tint("statusbar.space.header", "deep")

_HEADER_EDITORS = (
    "view_3d", "outliner", "properties", "preferences", "info", "console",
    "text_editor", "node_editor", "image_editor", "dopesheet_editor",
    "graph_editor", "nla_editor", "clip_editor", "sequence_editor",
    "spreadsheet", "file_browser",
)
for _editor in _HEADER_EDITORS:
    _tint(f"{_editor}.space.header", "header")

# --- blue selection / cursor accents outside widgets -----------------------
for _path in (
    "common.anim.playhead",
    "console.cursor",
    "console.line_output",
    "text_editor.cursor",
    "sequence_editor.text_strip_cursor",
    "outliner.active",
    "outliner.selected_highlight",
    "info.info_selected",
    "preferences.match",
    "properties.match",
):
    _accent(_path)


# --- contrast pairs --------------------------------------------------------
# (foreground, background, ideal ratio, background-underlay for alpha)
# The builder verifies these before/after and nudges background lightness if
# the retint loses more than a hair of contrast.
def _w(name: str, field: str) -> str:
    return f"user_interface.{name}.{field}"


CONTRAST_PAIRS = [
    (_w("wcol_regular", "text"), _w("wcol_regular", "inner"), 4.5, None),
    (_w("wcol_regular", "text_sel"), _w("wcol_regular", "inner_sel"), 4.5, None),
    (_w("wcol_tool", "text_sel"), _w("wcol_tool", "inner_sel"), 4.5, None),
    (_w("wcol_toolbar_item", "text_sel"), _w("wcol_toolbar_item", "inner_sel"), 4.5, None),
    (_w("wcol_radio", "text_sel"), _w("wcol_radio", "inner_sel"), 4.5, None),
    (_w("wcol_option", "text_sel"), _w("wcol_option", "inner_sel"), 4.5, None),
    (_w("wcol_toggle", "text_sel"), _w("wcol_toggle", "inner_sel"), 4.5, None),
    (_w("wcol_text", "text"), _w("wcol_text", "inner"), 4.5, None),
    (_w("wcol_num", "text"), _w("wcol_num", "inner"), 4.5, None),
    (_w("wcol_num", "text"), _w("wcol_num", "item"), 4.5, None),
    (_w("wcol_numslider", "text"), _w("wcol_numslider", "item"), 4.5, None),
    (_w("wcol_menu", "text"), _w("wcol_menu", "inner"), 4.5, None),
    (_w("wcol_menu", "text_sel"), _w("wcol_menu", "inner_sel"), 4.5,
     _w("wcol_menu", "inner")),
    (_w("wcol_menu_back", "text"), _w("wcol_menu_back", "inner"), 4.5, None),
    (_w("wcol_menu_back", "text_sel"), _w("wcol_menu_back", "inner_sel"), 4.5, None),
    (_w("wcol_pie_menu", "text"), _w("wcol_pie_menu", "inner"), 4.5, None),
    (_w("wcol_pie_menu", "text_sel"), _w("wcol_pie_menu", "inner_sel"), 4.5, None),
    (_w("wcol_tooltip", "text"), _w("wcol_tooltip", "inner"), 4.5, None),
    (_w("wcol_tooltip", "text_sel"), _w("wcol_tooltip", "inner_sel"), 4.5, None),
    (_w("wcol_menu_item", "text"), _w("wcol_menu_item", "inner"), 4.5,
     _w("wcol_menu_back", "inner")),
    (_w("wcol_menu_item", "text_sel"), _w("wcol_menu_item", "inner_sel"), 4.5, None),
    (_w("wcol_tab", "text"), _w("wcol_tab", "inner"), 4.5, None),
    (_w("wcol_tab", "text_sel"), _w("wcol_tab", "inner_sel"), 3.0, None),
    (_w("wcol_list_item", "text"), _w("wcol_list_item", "inner"), 4.5,
     "outliner.space.back"),
    (_w("wcol_list_item", "text_sel"), _w("wcol_list_item", "inner_sel"), 4.5, None),
    (_w("wcol_progress", "text"), _w("wcol_progress", "inner"), 4.5, None),
    (_w("wcol_progress", "text"), _w("wcol_progress", "item"), 4.5, None),
    ("user_interface.panel_title", "user_interface.panel_header", 4.5, None),
    ("user_interface.panel_text", "user_interface.panel_back", 4.5, None),
    ("user_interface.panel_text", "user_interface.panel_header", 4.5, None),
    ("topbar.space.text", "topbar.space.back", 4.5, None),
    ("statusbar.space.text", "statusbar.space.back", 3.0, None),
    ("statusbar.space.text_hi", "statusbar.space.back", 4.5, None),
    ("info.info_selected_text", "info.info_selected", 4.5, None),
    ("outliner.space.text", "outliner.active", 3.0, None),
    ("outliner.space.text", "outliner.selected_highlight", 3.0, None),
]

for _editor, _ideal in (
    ("view_3d", 4.5), ("properties", 4.5), ("preferences", 4.5),
    ("outliner", 4.5), ("info", 3.0), ("console", 4.5), ("text_editor", 4.5),
    ("node_editor", 4.5), ("image_editor", 4.5), ("dopesheet_editor", 3.0),
    ("graph_editor", 3.0), ("nla_editor", 3.0), ("clip_editor", 3.0),
    ("sequence_editor", 3.0), ("spreadsheet", 4.5), ("file_browser", 4.5),
):
    CONTRAST_PAIRS.append(
        (f"{_editor}.space.text", f"{_editor}.space.header", _ideal,
         f"{_editor}.space.back")
    )


# --- properties that must never change (used by tests/validation) ----------
UNTOUCHED = (
    "view_3d.space.back",
    "view_3d.grid",
    "view_3d.object_selected",
    "node_editor.space.back",
    "node_editor.wire",
    "common.anim.keyframe_selected",
    "common.anim.keyframe_extreme",
    "user_interface.wcol_state.error",
    "user_interface.wcol_state.warning",
    "user_interface.wcol_state.success",
    "user_interface.wcol_curve.inner",
    "user_interface.axis_x",
    "user_interface.axis_y",
    "user_interface.axis_z",
)
