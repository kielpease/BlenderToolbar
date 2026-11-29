"""Selection commands with Blender-native undo and explicit Object Mode checks."""

import bpy
from . import floating


def selected_editable(context) -> list:
    """Return selected objects whose properties can be changed in this view layer."""
    return list(context.selected_editable_objects)


class BLENDERTOOLBAR_OT_set_location_lock(bpy.types.Operator):
    bl_idname = 'blender_toolbar.set_location_lock'
    bl_label = 'Set Selected Transform Locks'
    bl_options = {'REGISTER', 'UNDO'}

    locked: bpy.props.BoolProperty(default=True)

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(selected_editable(context))

    def execute(self, context):
        objects = selected_editable(context)
        for obj in objects:
            obj.lock_location = (self.locked,) * 3
            obj.lock_rotation = (self.locked,) * 3
            obj.lock_rotation_w = self.locked
            obj.lock_scale = (self.locked,) * 3
        self.report({'INFO'}, f"{'Locked' if self.locked else 'Unlocked'} location, rotation and scale on {len(objects)} object(s)")
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_rename_selected(bpy.types.Operator):
    bl_idname = 'blender_toolbar.rename_selected'
    bl_label = 'Rename Selected Objects'
    bl_options = {'REGISTER', 'UNDO'}

    base_name: bpy.props.StringProperty(name='Name', maxlen=63)
    cancel = floating.cancel_window
    modal = floating.modal

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(selected_editable(context))

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        with floating.invocation_context(context) as source:
            objects = selected_editable(source)
            active = source.active_object
            self.base_name = active.name if active in objects else objects[0].name
        return floating.show(self, context, width=360, confirm_text='Rename')

    def draw(self, context):
        self.layout.prop(self.properties, 'base_name')
        try:
            with floating.invocation_context(context) as source:
                count = len(selected_editable(source))
        except ValueError as error:
            self.layout.label(text=str(error), icon='ERROR')
            return
        if count > 1:
            self.layout.label(text=f'{count} objects: Name_001, Name_002, ...')

    @floating.close_on_finish
    def execute(self, context):
        try:
            with floating.invocation_context(context) as source:
                return self.rename(source)
        except ValueError as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}

    def rename(self, context):
        name = self.base_name.strip()
        if not name:
            self.report({'WARNING'}, 'Enter a non-empty name')
            return {'CANCELLED'}
        objects = selected_editable(context)
        if not objects:
            self.report({'WARNING'}, 'No editable objects are selected')
            return {'CANCELLED'}
        active = context.active_object
        objects.sort(key=lambda obj: (obj != active, obj.name))
        for index, obj in enumerate(objects, 1):
            obj.name = name if len(objects) == 1 else f'{name}_{index:03}'
        return {'FINISHED'}


CLASSES = (BLENDERTOOLBAR_OT_set_location_lock, BLENDERTOOLBAR_OT_rename_selected)
