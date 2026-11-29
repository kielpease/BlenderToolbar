"""Create requested scene objects in the dispatcher's validated viewport context."""

import bpy


class BLENDERTOOLBAR_OT_add_area_light(bpy.types.Operator):
    bl_idname = 'blender_toolbar.add_area_light'
    bl_label = 'Add Rectangular Area Light'
    bl_options = {'REGISTER', 'UNDO'}
    width: bpy.props.FloatProperty(name='Width', default=2, min=0.001, unit='LENGTH')
    height: bpy.props.FloatProperty(name='Height', default=1, min=0.001, unit='LENGTH')

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bpy.ops.object.light_add.poll()

    def execute(self, context):
        result = bpy.ops.object.light_add(type='AREA', location=context.scene.cursor.location)
        if 'FINISHED' not in result:
            return {'CANCELLED'}
        light = context.active_object.data
        light.shape, light.size, light.size_y = 'RECTANGLE', self.width, self.height
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_add_rectangle_curve(bpy.types.Operator):
    bl_idname = 'blender_toolbar.add_rectangle_curve'
    bl_label = 'Add Rectangle Curve'
    bl_options = {'REGISTER', 'UNDO'}
    width: bpy.props.FloatProperty(name='Width', default=2, min=0.001, unit='LENGTH')
    height: bpy.props.FloatProperty(name='Height', default=1, min=0.001, unit='LENGTH')

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and context.collection is not None and context.collection.is_editable

    def execute(self, context):
        curve = bpy.data.curves.new('Rectangle', 'CURVE')
        curve.dimensions, curve.fill_mode = '2D', 'NONE'
        spline = curve.splines.new('POLY')
        spline.points.add(3)
        for point, (x, y) in zip(spline.points, ((-1, -1), (1, -1), (1, 1), (-1, 1))):
            point.co = (x * self.width / 2, y * self.height / 2, 0, 1)
        spline.use_cyclic_u = True
        obj = bpy.data.objects.new('Rectangle', curve)
        context.collection.objects.link(obj)
        obj.location = context.scene.cursor.location
        for previous in context.selected_objects:
            previous.select_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj
        return {'FINISHED'}


CLASSES = (BLENDERTOOLBAR_OT_add_area_light, BLENDERTOOLBAR_OT_add_rectangle_curve)
