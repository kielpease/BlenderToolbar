"""Interactive command popups; execution policy belongs to actions."""

import bpy
from ..actions import floating
from ..icons import native as native_icons

from ..actions.mesh_actions import ACTIONS, action_items, run_in_viewport


class BLENDERTOOLBAR_OT_run_popup_action(bpy.types.Operator):
    bl_idname = "blender_toolbar.run_popup_action"
    bl_label = "Run Toolbar Action"
    bl_options = {"INTERNAL"}

    action: bpy.props.EnumProperty(items=action_items)
    viewport_id: bpy.props.StringProperty()

    def execute(self, context):
        error = run_in_viewport(context, self.viewport_id, self.action, record_undo=True)
        if error:
            self.report({'WARNING'}, error)
            return {'CANCELLED'}
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_action_popup(bpy.types.Operator):
    bl_idname = "blender_toolbar.action_popup"
    bl_label = "Toolbar Action"
    bl_options = {"INTERNAL"}

    action: bpy.props.EnumProperty(items=action_items)
    viewport_id: bpy.props.StringProperty()

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        return floating.show(self, context, width=300, confirm_text='Close')

    def draw(self, context):
        entry = ACTIONS[self.action]
        artwork = native_icons.icon_value(entry.icon)
        icon = {'icon_value': artwork} if artwork else {'icon': entry.native_icon}
        self.layout.label(text=entry.label, **icon)
        self.layout.label(text=entry.description)
        self.layout.operator_context = 'EXEC_DEFAULT'
        command = self.layout.operator('blender_toolbar.run_popup_action', text=entry.label,
                                       **icon)
        command.action = self.action
        command.viewport_id = self.viewport_id

    @floating.close_on_finish
    def execute(self, context):
        return {'FINISHED'}


CLASSES = (BLENDERTOOLBAR_OT_run_popup_action, BLENDERTOOLBAR_OT_action_popup)
