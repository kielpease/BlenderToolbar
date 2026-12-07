"""Quiet background for native dialogs in their independent window canvases."""

import bpy

from ..actions.floating import is_panel
from ..actions import floating


def preferred_size(context, identifier, properties):
    """Choose a compact initial client size before Blender positions its controls."""
    from ..preferences.buttons import get_preferences, initialize, extension_data
    from ..actions.mesh_actions import MENUS
    preferences = get_preferences(context)
    initialize(preferences)
    width, height = {
        'setup': (960, min(600, 385 + 25 * len(preferences.buttons))),
        'render_controls': (480, 600),
        'scene_materials': (640, 354),
        'rename_selected': (360, 265),
        'action_popup': (300, 180),
        'custom_command': (640, 480),
        'custom_menu_editor': (760, 240 + 25 * len(MENUS.get(properties.get('identifier'), {}).get('items', []))),
        'custom_menu': (340, 90 + 25 * len(MENUS.get(properties.get('menu_id'), {}).get('items', []))),
        'manage_custom': (600, 160 + 25 * sum(len(v) for v in extension_data(preferences).values())),
    }.get(identifier.split('.')[-1], (640, 480))
    scale = context.preferences.system.ui_scale or 1
    source = floating._windows.get(context.window.as_pointer(), {})
    origin = next((w for w in context.window_manager.windows if w.as_pointer() == source.get('origin_window')), context.window)
    return (max(201, min(int((width + 45) * scale), origin.width - 24)),
            max(201, int(height * scale)))


class _PanelDraw:
    """Draw an operator's native RNA fields using a panel's layout."""
    def __init__(self, owner, layout):
        self.owner, self.layout = owner, layout

    def __getattr__(self, name):
        return getattr(self.owner, name)


class BLENDERTOOLBAR_OT_apply_panel(bpy.types.Operator):
    bl_idname = 'blender_toolbar.apply_panel'
    bl_label = 'Apply Panel'
    bl_options = {'INTERNAL'}

    def execute(self, context):
        entry = floating._windows.get(context.window.as_pointer())
        if entry is None:
            return {'CANCELLED'}
        owner = entry['owner']
        namespace, name = entry['operator'].split('.')
        kwargs = owner.as_keywords(ignore=tuple(p.identifier for p in owner.rna_type.properties
                                                if p.type == 'COLLECTION' or p.identifier == 'rna_type'))
        return getattr(getattr(bpy.ops, namespace), name)('EXEC_DEFAULT', **kwargs)


class BLENDERTOOLBAR_PT_window(bpy.types.Panel):
    bl_label = 'BlenderToolbar'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'output'
    bl_options = {'HIDE_HEADER'}
    bl_order = -1000

    @classmethod
    def poll(cls, context):
        return context.area.type == 'PROPERTIES' and is_panel(context)

    def draw(self, context):
        _draw_controls(self.layout, context)


class BLENDERTOOLBAR_PT_sidebar_window(bpy.types.Panel):
    bl_label = 'BlenderToolbar'
    bl_space_type = 'TEXT_EDITOR'
    bl_region_type = 'UI'
    bl_category = 'Toolbar'
    bl_options = {'HIDE_HEADER'}

    @classmethod
    def poll(cls, context):
        entry = floating._windows.get(context.window.as_pointer()) if context.window else None
        return entry is not None and entry.get('host') == 'SIDEBAR'

    def draw(self, context):
        _draw_controls(self.layout, context)


def _draw_controls(layout, context):
    entry = floating._windows.get(context.window.as_pointer())
    if not entry or 'owner' not in entry:
        return
    owner = entry['owner']
    layout.label(text=owner.bl_label)
    layout.separator()
    is_setup = entry['operator'] == 'blender_toolbar.setup'
    if is_setup:
        save = layout.row()
        save.scale_y = 1.7
        save.operator('blender_toolbar.apply_panel', text='Save Toolbar', icon='FILE_TICK')
        layout.separator()
    type(owner).draw(_PanelDraw(owner, layout), context)
    if entry['confirm_text'] and not is_setup:
        if entry['operator'] == 'blender_toolbar.rename_selected':
            layout.separator(factor=1.5)
            rename = layout.row()
            rename.scale_y = 1.8
            from ..icons import native
            rename.operator('blender_toolbar.apply_panel', text='Rename Objects',
                            icon_value=native.icon_value('RENAME'))
        else:
            layout.separator()
            layout.operator('blender_toolbar.apply_panel', text=entry['confirm_text'])


CLASSES = (BLENDERTOOLBAR_OT_apply_panel, BLENDERTOOLBAR_PT_window, BLENDERTOOLBAR_PT_sidebar_window)
