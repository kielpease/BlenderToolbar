"""Create requested scene objects in the dispatcher's validated viewport context."""

import bpy
import gpu
from bpy.app.handlers import persistent
from bpy_extras.view3d_utils import (
    region_2d_to_origin_3d, region_2d_to_vector_3d,
)
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from mathutils.geometry import intersect_line_plane


_placements = set()
_CORNERS = ((-1, -1), (1, -1), (1, 1), (-1, 1))
_WORLD_Z = Vector((0, 0, 1))


def _link_selected(context, name, data, location):
    obj = bpy.data.objects.new(name, data)
    context.collection.objects.link(obj)
    obj.location = location
    for previous in context.selected_objects:
        previous.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj
    return obj


def _create_rectangle(context, width, height, location):
    curve = bpy.data.curves.new('Rectangle', 'CURVE')
    curve.dimensions, curve.fill_mode = '2D', 'NONE'
    spline = curve.splines.new('POLY')
    spline.points.add(3)
    for point, (x, y) in zip(spline.points, _CORNERS):
        point.co = (x * width / 2, y * height / 2, 0, 1)
    spline.use_cyclic_u = True
    _link_selected(context, 'Rectangle', curve, location)


@persistent
def close_placements(_unused=None):
    for placement in tuple(_placements):
        placement.finish()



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
        _create_rectangle(context, self.width, self.height, context.scene.cursor.location)
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_drag_surface(bpy.types.Operator):
    """Drag opposite corners along world X/Y at the 3D cursor height."""

    bl_idname = 'blender_toolbar.drag_surface'
    bl_label = 'Drag to Size'
    bl_options = {'UNDO', 'INTERNAL'}

    shape: bpy.props.EnumProperty(items=(
        ('PLANE', 'Plane', ''),
        ('RECTANGLE', 'Rectangle Curve', ''),
    ))

    @classmethod
    def poll(cls, context):
        return (context.mode == 'OBJECT' and context.area is not None
                and context.area.type == 'VIEW_3D' and context.region_data is not None
                and context.collection is not None and context.collection.is_editable)

    def invoke(self, context, event):
        for placement in tuple(_placements):
            if placement.window == context.window:
                placement.finish()
        self.window = context.window
        self.area = context.area
        self.region = context.region
        self.scene = context.scene
        self.start = None
        self.end = None
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self.draw_preview, (), 'WINDOW', 'POST_VIEW')
        _placements.add(self)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def finish(self):
        if self.handle is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self.handle, 'WINDOW')
            self.handle = None
            _placements.discard(self)
        try:
            if self.area in tuple(self.window.screen.areas):
                self.area.tag_redraw()
        except ReferenceError:
            pass

    def cancel(self, context):
        self.finish()

    def modal(self, context, event):
        if (self.handle is None or context.window != self.window or context.scene != self.scene
                or self.area not in tuple(self.window.screen.areas) or self.area.type != 'VIEW_3D'
                or not self.poll(context)):
            self.finish()
            return {'CANCELLED'}
        if event.type in {'ESC', 'RIGHTMOUSE'} and event.value == 'PRESS':
            self.finish()
            return {'CANCELLED'}
        if event.type == 'MOUSEMOVE' and self.start is not None:
            self.update_corner(context.region_data, event)
            return {'RUNNING_MODAL'}
        if event.type != 'LEFTMOUSE':
            return {'PASS_THROUGH'} if self.start is None else {'RUNNING_MODAL'}
        if event.value == 'PRESS' and self.start is None:
            x, y = self.mouse(event)
            if not (0 <= x < self.region.width and 0 <= y < self.region.height):
                return {'PASS_THROUGH'}
            self.start = self.grid_point(context.region_data, event, self.scene.cursor.location)
            if self.start is None:
                self.report({'WARNING'}, 'Use Top view or tilt the viewport so you can see the X/Y grid')
                return {'RUNNING_MODAL'}
            self.end = self.start.copy()
            return {'RUNNING_MODAL'}
        if event.value == 'RELEASE' and self.start is not None:
            valid = self.update_corner(context.region_data, event)
            center, width, length = self.dimensions()
            if not valid or min(width, length) < 1e-5:
                self.finish()
                return {'CANCELLED'}
            return self.commit(context)
        return {'RUNNING_MODAL'}

    def commit(self, context):
        self.finish()
        center, length, width = self.dimensions()
        if self.shape == 'RECTANGLE':
            _create_rectangle(context, length, width, center)
        else:
            mesh = bpy.data.meshes.new('Plane')
            mesh.from_pydata([(x * length / 2, y * width / 2, 0) for x, y in _CORNERS],
                             [], [(0, 1, 2, 3)])
            uv = mesh.uv_layers.new(name='UVMap')
            for loop, (x, y) in zip(uv.uv, _CORNERS):
                loop.vector = ((x + 1) / 2, (y + 1) / 2)
            _link_selected(context, 'Plane', mesh, center)
        return {'FINISHED'}

    def mouse(self, event):
        return (event.mouse_x - self.region.x, event.mouse_y - self.region.y)

    def grid_point(self, region_data, event, plane_point):
        mouse = self.mouse(event)
        direction = region_2d_to_vector_3d(self.region, region_data, mouse)
        if abs(direction.z) < 1e-5:
            return None
        origin = region_2d_to_origin_3d(self.region, region_data, mouse)
        point = intersect_line_plane(origin, origin + direction, plane_point, _WORLD_Z)
        if point is None or (point - origin).dot(direction) < 0:
            return None
        point.z = plane_point.z
        return point

    def update_corner(self, region_data, event):
        point = self.grid_point(region_data, event, self.start)
        if point is None:
            return False
        delta = point - self.start
        if event.shift:
            size = max(abs(delta.x), abs(delta.y))
            delta.x = size if delta.x >= 0 else -size
            delta.y = size if delta.y >= 0 else -size
        self.end = self.start + delta
        self.area.tag_redraw()
        return True

    def dimensions(self):
        delta = self.end - self.start
        return (self.start + self.end) / 2, abs(delta.x), abs(delta.y)

    def draw_preview(self):
        context = bpy.context
        if context.window != self.window or context.area != self.area or self.start is None:
            return
        center, width, height = self.dimensions()
        outline = [center + Vector((x * width / 2, y * height / 2, 0))
                   for x, y in (*_CORNERS, _CORNERS[0])]
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        shader.bind()
        shader.uniform_float('color', (0.42, 1.0, 0.74, 1.0))
        batch_for_shader(shader, 'LINE_STRIP', {'pos': outline}).draw(shader)



CLASSES = (BLENDERTOOLBAR_OT_add_area_light, BLENDERTOOLBAR_OT_add_rectangle_curve,
           BLENDERTOOLBAR_OT_drag_surface)
