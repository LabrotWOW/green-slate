bl_info = {
    "name": "Green Slate",
    "author": "Видео Хак",
    "version": (1, 0, 0),
    "blender": (5, 3, 0),
    "location": "Edit ▸ Preferences ▸ Add-ons ▸ Green Slate, 3D View sidebar ▸ Green Slate",
    "description": "Green, grey and black accents for Blender with contrast-aware recolouring",
    "category": "Interface",
}

import bpy  # noqa: E402

from . import core, rules, transform, ui  # noqa: E402,F401  (keeps reload order obvious)


def register():
    for cls in ui.CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(ui.CLASSES):
        bpy.utils.unregister_class(cls)
