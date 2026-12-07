"""Create reusable, scene-local Geometry Nodes primitive generators."""

import bpy

from .creation import _link_selected


# Keep the generated node tree contract independent of its editable display name.
_GROUP_MARKER = "blender_toolbar_parametric_primitive"
# Label, generator node, and editable inputs (name, initial value, minimum, maximum).
PRIMITIVES = {
    'CUBE': ('Box', 'MeshCube', (
        ('Size', (2, 2, 2), 0.001, 10000), ('Vertices X', 2, 2, 256),
        ('Vertices Y', 2, 2, 256), ('Vertices Z', 2, 2, 256))),
    'UV_SPHERE': ('UV Sphere', 'MeshUVSphere', (
        ('Segments', 32, 3, 256), ('Rings', 16, 2, 256), ('Radius', 1.0, 0.001, 10000))),
    'ICO_SPHERE': ('Icosphere', 'MeshIcoSphere', (
        ('Radius', 1.0, 0.001, 10000), ('Subdivisions', 2, 1, 7))),
    'CYLINDER': ('Cylinder', 'MeshCylinder', (
        ('Vertices', 32, 3, 256), ('Side Segments', 1, 1, 128), ('Fill Segments', 1, 1, 128),
        ('Radius', 1.0, 0.001, 10000), ('Depth', 2.0, 0.001, 10000))),
    'CONE': ('Cone', 'MeshCone', (
        ('Vertices', 32, 3, 256), ('Side Segments', 1, 1, 128), ('Fill Segments', 1, 1, 128),
        ('Radius Top', 0.0, 0, 10000), ('Radius Bottom', 1.0, 0, 10000),
        ('Depth', 2.0, 0.001, 10000))),
    'PLANE': ('Plane', 'MeshGrid', (
        ('Size X', 2.0, 0.001, 10000), ('Size Y', 2.0, 0.001, 10000),
        ('Vertices X', 2, 2, 256), ('Vertices Y', 2, 2, 256))),
    'MESH_CIRCLE': ('Mesh Circle', 'MeshCircle', (
        ('Vertices', 32, 3, 256), ('Radius', 1.0, 0.001, 10000))),
    'RECTANGLE': ('Rectangle Curve', 'CurvePrimitiveQuadrilateral', (
        ('Width', 2.0, 0.001, 10000), ('Height', 1.0, 0.001, 10000))),
    'CURVE_CIRCLE': ('Curve Circle', 'CurvePrimitiveCircle', (
        ('Resolution', 32, 3, 256), ('Radius', 1.0, 0.001, 10000))),
}
_SHAPES = tuple((key, values[0], '') for key, values in PRIMITIVES.items())


def _group_for(shape):
    marker = f'1:{shape}'
    group = next((tree for tree in bpy.data.node_groups
                  if tree.bl_idname == 'GeometryNodeTree' and tree.get(_GROUP_MARKER) == marker), None)
    if group is not None:
        return group
    label, node_type, inputs = PRIMITIVES[shape]
    group = bpy.data.node_groups.new(f'Parametric {label}', 'GeometryNodeTree')
    try:
        group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        source = group.nodes.new('NodeGroupInput')
        generator = group.nodes.new('GeometryNode' + node_type)
        output = group.nodes.new('NodeGroupOutput')
        source.location, generator.location, output.location = (-240, 0), (0, 0), (650, 0)
        for name, default, minimum, maximum in inputs:
            socket_type = {int: 'NodeSocketInt', float: 'NodeSocketFloat', tuple: 'NodeSocketVector'}[type(default)]
            socket = group.interface.new_socket(name=name, in_out='INPUT', socket_type=socket_type)
            socket.min_value, socket.max_value = minimum, maximum
            socket.default_value = default
            if type(default) is float:
                socket.subtype = 'DISTANCE'
            group.links.new(source.outputs[socket.identifier], generator.inputs[name])

        geometry = generator.outputs[0]
        uv = generator.outputs.get('UV Map')
        if uv is not None:
            enabled = group.interface.new_socket(name='Generate UVs', in_out='INPUT', socket_type='NodeSocketBool')
            enabled.default_value = True
            store = group.nodes.new('GeometryNodeStoreNamedAttribute')
            store.data_type, store.domain = 'FLOAT2', 'CORNER'
            store.inputs['Name'].default_value = 'UVMap'
            switch = group.nodes.new('GeometryNodeSwitch')
            switch.input_type = 'GEOMETRY'
            store.location, switch.location = (220, -130), (440, 0)
            group.links.new(geometry, store.inputs['Geometry'])
            group.links.new(uv, store.inputs['Value'])
            group.links.new(source.outputs[enabled.identifier], switch.inputs['Switch'])
            group.links.new(geometry, switch.inputs['False'])
            group.links.new(store.outputs['Geometry'], switch.inputs['True'])
            geometry = switch.outputs['Output']
        group.links.new(geometry, output.inputs['Geometry'])
        group[_GROUP_MARKER] = marker
        return group
    except (RuntimeError, TypeError, ValueError, KeyError, AttributeError):
        bpy.data.node_groups.remove(group)
        raise


class BLENDERTOOLBAR_OT_add_parametric_primitive(bpy.types.Operator):
    bl_idname = 'blender_toolbar.add_parametric_primitive'
    bl_label = 'Add Parametric Primitive'
    bl_options = {'REGISTER', 'UNDO'}

    shape: bpy.props.EnumProperty(items=_SHAPES)

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and context.collection is not None and context.collection.is_editable

    def execute(self, context):
        try:
            group = _group_for(self.shape)
        except (RuntimeError, TypeError, ValueError, KeyError, AttributeError) as error:
            self.report({'ERROR'}, f'Unable to construct primitive generator: {error}')
            return {'CANCELLED'}
        label = PRIMITIVES[self.shape][0]
        if self.shape in {'RECTANGLE', 'CURVE_CIRCLE'}:
            data = bpy.data.curves.new(label, 'CURVE')
            data.dimensions, data.fill_mode = '2D', 'NONE'
        else:
            data = bpy.data.meshes.new(label)
        obj = _link_selected(context, label, data, context.scene.cursor.location)
        modifier = obj.modifiers.new(f'Parametric {label}', 'NODES')
        modifier.node_group = group
        return {'FINISHED'}


CLASSES = (BLENDERTOOLBAR_OT_add_parametric_primitive,)
