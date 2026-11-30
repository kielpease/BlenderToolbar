"""Edit the prototype button list from a popup in the toolbar area."""

import bpy

from ..icons import native as native_icons
from ..actions.mesh_actions import ACTIONS, action_items
from ..preferences.buttons import MAX_BUTTONS, append_button, get_preferences, initialize, layout_error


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
    action: bpy.props.EnumProperty(items=action_items, default=0)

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
        choose.action = button.action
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
    sizes = layout.row()
    sizes.prop(preferences, "button_height")
    sizes.prop(preferences, "font_size")
