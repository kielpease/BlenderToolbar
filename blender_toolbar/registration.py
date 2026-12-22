"""Register explicit resources in order and release them in reverse order."""

from contextlib import ExitStack

import bpy

from .actions import selection, viewports, viewport_focus, catalog, materials, floating as floating_windows, creation
from .icons import native as native_icons
from .preferences.buttons import CLASSES as PREFERENCE_CLASSES, load_saved_layout
from .ui import popups, setup, text_host, tooltips, customization, settings, workspace
from .ui import floating as floating_ui
from .ui import updates as updates_ui
from .integrations import updates

_resources = None
_CLASSES = (*PREFERENCE_CLASSES, *floating_ui.CLASSES, *selection.CLASSES, *creation.CLASSES, *popups.CLASSES, *customization.CLASSES, *settings.CLASSES, *updates_ui.CLASSES,
            setup.BLENDERTOOLBAR_OT_edit_buttons, setup.BLENDERTOOLBAR_OT_choose_action,
            setup.BLENDERTOOLBAR_OT_load_layout, setup.BLENDERTOOLBAR_OT_export_layout,
            setup.BLENDERTOOLBAR_OT_open_config_folder, setup.BLENDERTOOLBAR_OT_choose_splash,
            setup.BLENDERTOOLBAR_OT_reset_splash,
            text_host.BLENDERTOOLBAR_OT_toggle_host, text_host.BLENDERTOOLBAR_OT_click_button,
            text_host.BLENDERTOOLBAR_OT_setup, text_host.BLENDERTOOLBAR_OT_hover_button,
            text_host.BLENDERTOOLBAR_OT_overflow_action,
            viewports.BLENDERTOOLBAR_OT_remember_viewport,
            viewport_focus.BLENDERTOOLBAR_OT_viewport_focus,
            workspace.BLENDERTOOLBAR_OT_setup_workspace,
            tooltips.BLENDERTOOLBAR_OT_dismiss_help)


def register():
    """Install classes, drawing hooks, pass-through input observers, and load cleanup."""
    global _resources
    if _resources is not None:
        return
    load_saved_layout()
    with ExitStack() as resources:
        native_icons.load()
        resources.callback(native_icons.unload)
        for cls in _CLASSES:
            bpy.utils.register_class(cls)
            resources.callback(bpy.utils.unregister_class, cls)
        resources.callback(creation.close_placements)
        bpy.types.TEXT_HT_header.append(text_host._draw_header)
        resources.callback(bpy.types.TEXT_HT_header.remove, text_host._draw_header)
        bpy.types.NODE_HT_header.append(settings.draw_material_header)
        resources.callback(bpy.types.NODE_HT_header.remove, settings.draw_material_header)
        handle = bpy.types.SpaceTextEditor.draw_handler_add(text_host._draw_toolbar, (), 'WINDOW', 'POST_PIXEL')
        resources.callback(bpy.types.SpaceTextEditor.draw_handler_remove, handle, 'WINDOW')
        for space_type in tooltips.SPACE_TYPES:
            handle = space_type.draw_handler_add(tooltips.draw, (), 'WINDOW', 'POST_PIXEL')
            resources.callback(space_type.draw_handler_remove, handle, 'WINDOW')
        for region_type in tooltips.VIEWPORT_OVERLAY_REGIONS:
            handle = bpy.types.SpaceView3D.draw_handler_add(tooltips.draw, (), region_type, 'POST_PIXEL')
            resources.callback(bpy.types.SpaceView3D.draw_handler_remove, handle, region_type)
        keyconfig = bpy.context.window_manager.keyconfigs.addon
        if keyconfig is not None:
            keymap = keyconfig.keymaps.new(name='Window')
            for event_type, value in (('MOUSEMOVE', 'ANY'), ('LEFTMOUSE', 'PRESS'),
                                      ('RIGHTMOUSE', 'PRESS'), ('MIDDLEMOUSE', 'PRESS'),
                                      ('ESC', 'PRESS'), ('WINDOW_DEACTIVATE', 'ANY')):
                item = keymap.keymap_items.new(tooltips.BLENDERTOOLBAR_OT_dismiss_help.bl_idname,
                                              event_type, value, any=True, head=True)
                resources.callback(keymap.keymap_items.remove, item)
            keymap = keyconfig.keymaps.new(name='Text', space_type='TEXT_EDITOR')
            for operator, event_type, value in (
                (text_host.BLENDERTOOLBAR_OT_click_button, 'LEFTMOUSE', 'RELEASE'),
                (text_host.BLENDERTOOLBAR_OT_click_button, 'LEFTMOUSE', 'PRESS'),
                (text_host.BLENDERTOOLBAR_OT_setup, 'RIGHTMOUSE', 'RELEASE'),
                (text_host.BLENDERTOOLBAR_OT_setup, 'RIGHTMOUSE', 'PRESS'),
                (text_host.BLENDERTOOLBAR_OT_hover_button, 'MOUSEMOVE', 'ANY'),
            ):
                item = keymap.keymap_items.new(operator.bl_idname, event_type, value, head=True)
                resources.callback(keymap.keymap_items.remove, item)
            keymap = keyconfig.keymaps.new(name='3D View', space_type='VIEW_3D', region_type='WINDOW')
            for event_type, value in (
                ('LEFTMOUSE', 'PRESS'), ('MIDDLEMOUSE', 'PRESS'), ('RIGHTMOUSE', 'PRESS'),
                ('WHEELUPMOUSE', 'PRESS'), ('WHEELDOWNMOUSE', 'PRESS'),
                ('TRACKPADPAN', 'ANY'), ('TRACKPADZOOM', 'ANY'), ('NDOF_MOTION', 'ANY'),
            ):
                item = keymap.keymap_items.new(viewports.BLENDERTOOLBAR_OT_remember_viewport.bl_idname,
                                              event_type, value, any=True, head=True)
                resources.callback(keymap.keymap_items.remove, item)
        viewport_focus.register_shortcut(resources)
        for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
            handlers.append(creation.close_placements)
            resources.callback(handlers.remove, creation.close_placements)
        bpy.app.handlers.load_pre.append(viewport_focus.on_load)
        resources.callback(bpy.app.handlers.load_pre.remove, viewport_focus.on_load)
        resources.callback(viewport_focus.cleanup)
        bpy.app.handlers.load_post.append(viewports.clear_targets)
        resources.callback(bpy.app.handlers.load_post.remove, viewports.clear_targets)
        resources.callback(viewports.clear_targets)
        resources.callback(text_host._hover.clear)
        resources.callback(catalog.clear)
        resources.callback(materials.cancel_framing)
        bpy.app.handlers.load_pre.append(materials.cancel_framing)
        resources.callback(bpy.app.handlers.load_pre.remove, materials.cancel_framing)
        bpy.app.handlers.load_pre.append(tooltips.clear)
        resources.callback(bpy.app.handlers.load_pre.remove, tooltips.clear)
        resources.callback(tooltips.clear)
        resources.callback(workspace.cancel_startup_setup)
        bpy.app.handlers.load_pre.append(workspace.cancel_startup_setup)
        resources.callback(bpy.app.handlers.load_pre.remove, workspace.cancel_startup_setup)
        bpy.app.handlers.load_post.append(workspace.after_load)
        resources.callback(bpy.app.handlers.load_post.remove, workspace.after_load)
        workspace.schedule_startup()
        bpy.app.handlers.load_pre.append(floating_windows.on_load)
        resources.callback(bpy.app.handlers.load_pre.remove, floating_windows.on_load)
        bpy.app.handlers.load_post.append(floating_windows.after_load)
        resources.callback(bpy.app.handlers.load_post.remove, floating_windows.after_load)
        resources.callback(floating_windows.close_all)
        floating_windows.after_load()
        resources.callback(updates.shutdown)
        updates.schedule_startup()
        _resources = resources.pop_all()


def unregister():
    """Remove owned resources and cached viewport pointers, including partial registrations."""
    global _resources
    if _resources is not None:
        resources, _resources = _resources, None
        resources.close()
