"""Edit the prototype button list from a popup in the toolbar area."""

from pathlib import Path
import sys

import bpy
from bpy_extras.io_utils import ExportHelper, ImportHelper

from ..icons import native as native_icons
from ..actions.mesh_actions import ACTIONS, ACTION_ALIASES, action_picker_items
from ..preferences.buttons import (
    MAX_BUTTONS, append_button, export_layout, get_preferences, import_layout, initialize, layout_error,
)


class BLENDERTOOLBAR_OT_open_config_folder(bpy.types.Operator):
    bl_idname = 'blender_toolbar.open_config_folder'
    bl_label = 'Open Blender Config Folder'
    bl_description = 'Open this Blender installation?s user configuration folder'

    def execute(self, context):
        try:
            folder = bpy.utils.user_resource('CONFIG', create=True)
            if not folder:
                raise OSError('Blender could not locate its user configuration folder')
            return bpy.ops.wm.path_open(filepath=folder)
        except (OSError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}


class BLENDERTOOLBAR_OT_choose_splash(bpy.types.Operator, ImportHelper):
    bl_idname = 'blender_toolbar.choose_splash'
    bl_label = 'Choose Startup Splash'
    bl_description = 'Use a PNG as the Blender startup splash for this Windows account'
    filename_ext = '.png'
    filter_glob: bpy.props.StringProperty(default='*.png', options={'HIDDEN'})

    def execute(self, context):
        from ..actions import splash
        try:
            splash.set_image(Path(self.filepath))
        except OSError as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Splash saved. Launch Blender from the Start menu to see it at startup')
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_reset_splash(bpy.types.Operator):
    bl_idname = 'blender_toolbar.reset_splash'
    bl_label = 'Reset Startup Splash'
    bl_description = 'Remove the custom startup image for this Windows account'

    def execute(self, context):
        from ..actions import splash
        try:
            splash.set_image(None)
        except OSError as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Custom splash cleared for future Blender launches')
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_load_layout(bpy.types.Operator, ImportHelper):
    bl_idname = 'blender_toolbar.load_layout'
    bl_label = 'Load Toolbar Layout'
    filename_ext = '.json'
    filter_glob: bpy.props.StringProperty(default='*.json', options={'HIDDEN'})

    def execute(self, context):
        try:
            import_layout(get_preferences(context), Path(self.filepath))
        except (OSError, ValueError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Layout loaded. Click Save Toolbar to make it the startup default')
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_export_layout(bpy.types.Operator, ExportHelper):
    bl_idname = 'blender_toolbar.export_layout'
    bl_label = 'Export Toolbar Layout'
    filename_ext = '.json'
    filter_glob: bpy.props.StringProperty(default='*.json', options={'HIDDEN'})

    def execute(self, context):
        try:
            export_layout(get_preferences(context), Path(self.filepath))
        except (OSError, ValueError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_edit_buttons(bpy.types.Operator):
    bl_idname = "blender_toolbar.edit_buttons"
    bl_label = "Edit Toolbar Buttons"
    bl_options = {"INTERNAL"}

    operation: bpy.props.EnumProperty(items=(
        ("ADD", "Add", ""),
        ("SEPARATOR", "Add Separator", ""),
        ("REMOVE", "Remove", ""),
        ("SELECT", "Select for Reordering", ""),
        ("UP", "Move Left", ""),
        ("DOWN", "Move Right", ""),
    ))
    index: bpy.props.IntProperty(default=-1)

    def execute(self, context):
        preferences = get_preferences(context)
        if preferences is None:
            return {"CANCELLED"}
        initialize(preferences)
        buttons = preferences.buttons
        if self.operation in {"ADD", "SEPARATOR"}:
            if len(buttons) >= MAX_BUTTONS:
                return {"CANCELLED"}
            append_button(preferences)
            preferences.reorder_button_id = buttons[-1].button_id
            if self.operation == "SEPARATOR":
                buttons[-1].kind = "SEPARATOR"
                buttons[-1].icon = "NONE"
        elif self.operation == "SELECT" and 0 <= self.index < len(buttons):
            preferences.reorder_button_id = buttons[self.index].button_id
        elif self.operation in {"UP", "DOWN"}:
            index = next((i for i, button in enumerate(buttons)
                          if button.button_id == preferences.reorder_button_id), -1)
            destination = index + (-1 if self.operation == "UP" else 1)
            if not (0 <= index < len(buttons) and 0 <= destination < len(buttons)):
                return {"CANCELLED"}
            buttons.move(index, destination)
        elif not 0 <= self.index < len(buttons):
            return {"CANCELLED"}
        elif self.operation == "REMOVE":
            buttons.remove(self.index)
        if context.area is not None:
            context.area.tag_redraw()
        return {"FINISHED"}


class BLENDERTOOLBAR_OT_choose_action(bpy.types.Operator):
    """Search supported Blender actions for one toolbar button."""

    bl_idname = "blender_toolbar.choose_action"
    bl_label = "Search Toolbar Actions"
    bl_options = {"INTERNAL"}
    bl_property = "action"

    button_id: bpy.props.StringProperty()
    action: bpy.props.EnumProperty(items=action_picker_items, default=0)

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        preferences = get_preferences(context)
        if preferences is None:
            return {"CANCELLED"}
        for button in preferences.buttons:
            if button.button_id == self.button_id:
                button.action = self.action
                if ACTIONS[self.action].properties_context:
                    button.popup = True
                if context.area is not None:
                    context.area.tag_redraw()
                return {"FINISHED"}
        self.report({"WARNING"}, "The toolbar button was removed")
        return {"CANCELLED"}


def _setup_columns(layout):
    """Keep headings and controls aligned with space between each column."""
    row = layout.row(align=False)
    weights = (0.22, 0.28, 0.24, 0.10, 0.16)
    columns = []
    remaining = row
    for index, weight in enumerate(weights[:-1]):
        split = remaining.split(factor=weight / sum(weights[index:]), align=False)
        columns.append(split.column(align=False))
        remaining = split.column(align=False)
    columns.append(remaining)
    return columns


def draw_setup(layout, preferences):
    """Draw the live settings."""
    from .workspace import status
    from .updates import draw_updates
    draw_updates(layout, bpy.context, compact=True)
    layout.separator()
    layout.prop(preferences, 'popup_host', text='Other Toolbar Windows')
    if preferences.popup_host == 'SIDEBAR':
        layout.label(text='Applies next time a toolbar window opens. Drag the sidebar divider to widen it.')
    shortcuts = layout.row(align=True)
    shortcuts.prop(preferences, 'viewport_focus_spacebar')
    key = shortcuts.row()
    key.enabled = preferences.viewport_focus_spacebar
    key.prop(preferences, 'viewport_focus_key')
    files = layout.row(align=True)
    files.operator_context = 'INVOKE_DEFAULT'
    files.operator('blender_toolbar.load_layout', text='Load Layout', icon='FILE_FOLDER')
    files.operator('blender_toolbar.export_layout', text='Export Layout', icon='EXPORT')
    layout.operator('blender_toolbar.open_config_folder', icon='FILE_FOLDER')
    if sys.platform == 'win32':
        splash = layout.row(align=True)
        splash.operator_context = 'INVOKE_DEFAULT'
        splash.operator('blender_toolbar.choose_splash', icon='IMAGE_DATA')
        splash.operator('blender_toolbar.reset_splash', icon='LOOP_BACK')
    layout.separator()
    selected = next((i for i, button in enumerate(preferences.buttons)
                     if button.button_id == preferences.reorder_button_id), -1)
    for column, heading in zip(_setup_columns(layout), ("Label / Group", "Action", "Icon", "Popup", "Select / Remove")):
        column.label(text=heading)
    layout.separator(factor=0.4)
    icon_errors = native_icons.errors()
    if icon_errors:
        key, reason = next(iter(icon_errors.items()))
        layout.label(text=f"Icon fallback: {key} ({reason})", icon="ERROR")
    if layout_error():
        layout.label(text=f"Layout could not load: {layout_error()}", icon="ERROR")
    entries = layout.column(align=False)
    for index, button in enumerate(preferences.buttons):
        row = entries.row(align=False)
        row.scale_y = 1.15
        label, picker, icon, popup, controls = _setup_columns(row)
        label.prop(button, "label", text="")
        picker.enabled = button.kind == "BUTTON"
        picker.operator_context = "INVOKE_DEFAULT"
        choose = picker.operator("blender_toolbar.choose_action", text="Separator / Group" if button.kind == "SEPARATOR" else ACTIONS[button.action].label, icon="VIEWZOOM")
        choose.button_id = button.button_id
        choose.action = ACTION_ALIASES.get(button.action, button.action)
        icon.enabled = button.kind == "BUTTON"
        icon.prop(button, "icon", text="")
        popup.enabled = (button.kind == "BUTTON" and ACTIONS[button.action].properties_context is None
                         and not ACTIONS[button.action].panel and not ACTIONS[button.action].menu_id)
        popup.prop(button, "popup", text="")
        controls = controls.row(align=False)
        for operation, icon in (
            ("SELECT", "RADIOBUT_ON" if index == selected else "RADIOBUT_OFF"),
            ("REMOVE", "X"),
        ):
            edit = controls.operator("blender_toolbar.edit_buttons", text="", icon=icon)
            edit.operation = operation
            edit.index = index
    reorder = layout.row(align=True)
    reorder.operator_context = "EXEC_DEFAULT"
    reorder.label(text="Reorder Selected Button")
    for operation, label, icon, enabled in (
        ("UP", "Up", "TRIA_UP", selected > 0),
        ("DOWN", "Down", "TRIA_DOWN", 0 <= selected < len(preferences.buttons) - 1),
    ):
        control = reorder.row(align=True)
        control.enabled = enabled
        edit = control.operator("blender_toolbar.edit_buttons", text=label, icon=icon)
        edit.operation = operation
        edit.index = -1
    layout.separator(factor=0.7)
    row = layout.row(align=False)
    row.scale_y = 1.15
    row.enabled = len(preferences.buttons) < MAX_BUTTONS
    row.operator("blender_toolbar.edit_buttons", text="Add Button", icon="ADD").operation = "ADD"
    row.operator("blender_toolbar.edit_buttons", text="Add Separator", icon="REMOVE").operation = "SEPARATOR"
    if len(preferences.buttons) >= MAX_BUTTONS:
        layout.label(text=f"Layout limit reached ({MAX_BUTTONS} buttons and separators)", icon="INFO")
    row = layout.row(align=False)
    row.operator_context = 'INVOKE_DEFAULT'
    row.operator('blender_toolbar.custom_command', text='Add Custom Action', icon='CONSOLE')
    row.operator('blender_toolbar.custom_menu_editor', text='New Menu', icon='ADD')
    row.operator('blender_toolbar.manage_custom', text='Manage Custom', icon='PREFERENCES')
    layout.operator('blender_toolbar.setup_workspace', text='Set Up Full-Width Top Toolbar', icon='TOPBAR')
    if status():
        layout.label(text=status())
    layout.separator(factor=0.7)
    layout.label(text="Name a separator to label a group. Click a viewport before using its commands.")
    layout.label(text="Popup launches a command. Materials and Render open their own panels.")
    layout.separator(factor=0.7)
    colors = layout.row()
    colors.prop(preferences, "button_color")
    colors.prop(preferences, 'button_highlight_color')
    icons = layout.row()
    icons.prop(preferences, 'custom_icon_color')
    tint = icons.row()
    tint.enabled = preferences.custom_icon_color
    tint.prop(preferences, 'icon_color')
    sizes = layout.row()
    sizes.prop(preferences, "button_height")
    sizes.prop(preferences, "font_size")
    sizes.prop(preferences, 'button_radius')
