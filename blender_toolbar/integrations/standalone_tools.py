"""Prefer enabled independent tools without importing or enabling their add-ons."""

import bpy

OPERATORS = {
    'blender_toolbar.scene_materials': 'blender_material_browser.open',
    'blender_toolbar.render_controls': 'renderview_pro.open_render_settings',
    # Compatibility for saved layouts; no retired add-on import/install is needed.
    'blender_render_controls.start_render': 'renderview_pro.start_render_queue',
    'blender_toolbar.rename_selected': 'blender_object_renamer.open',
}


def registered_operator(identifier: str):
    """Return an installed registered replacement, or retain the bundled fallback."""
    replacement = OPERATORS.get(identifier)
    if replacement is None:
        return None
    namespace, name = replacement.split('.')
    operator = getattr(getattr(bpy.ops, namespace), name)
    try:
        operator.get_rna_type()
    except (AttributeError, KeyError, RuntimeError):
        return None
    return operator
