"""Engine-aware scene controls and a scene-wide material/node browser."""

import bpy
from ..actions import floating

from ..actions.materials import scene_materials, open_material_graph, graph_label


def draw_material_header(self, context):
    """Label the pinned material without replacing Blender's header drawing."""
    label = graph_label(context)
    if label:
        self.layout.label(text=label, icon='MATERIAL')


def _engine_changed(self, context):
    if not self.initializing:
        context.scene.render.engine = self.engine


def _prop_if(layout, owner, name, text=None):
    if owner is not None and name in owner.bl_rna.properties:
        layout.prop(owner, name, **({'text': text} if text is not None else {}))


class BLENDERTOOLBAR_OT_render_controls(bpy.types.Operator):
    bl_idname = 'blender_toolbar.render_controls'
    bl_label = 'Cycles / EEVEE Render Controls'
    initializing: bpy.props.BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    engine: bpy.props.EnumProperty(name='Engine', items=(('CYCLES', 'Cycles', ''),
                                                        ('BLENDER_EEVEE', 'EEVEE', '')),
                                    update=_engine_changed)
    viewport_id: bpy.props.StringProperty(options={'HIDDEN'})

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        self.initializing = True
        self.engine = context.scene.render.engine if context.scene.render.engine in {
            'CYCLES', 'BLENDER_EEVEE'} else 'CYCLES'
        self.initializing = False
        self.viewport_id = floating.source_area_id(context)
        return floating.show(self, context, width=480, confirm_text='Close')

    def draw(self, context):
        layout, scene = self.layout, context.scene
        layout.prop(self.properties, 'engine')
        box = layout.box()
        engine = scene.render.engine
        if engine == 'CYCLES':
            cycles = scene.cycles
            box.label(text='Cycles Sampling')
            for name in ('device', 'preview_samples', 'samples', 'use_adaptive_sampling',
                         'adaptive_threshold', 'use_denoising', 'use_preview_denoising'):
                row = box.row()
                if name == 'adaptive_threshold':
                    row.enabled = cycles.use_adaptive_sampling
                _prop_if(row, cycles, name, 'Render Samples' if name == 'samples' else None)
            memory = layout.box()
            memory.label(text='Cycles Memory')
            _prop_if(memory, cycles, 'tile_size', 'Render Tile Size')
        elif engine == 'BLENDER_EEVEE':
            eevee = getattr(scene, 'eevee', None)
            box.label(text='EEVEE Sampling')
            for name in ('taa_samples', 'taa_render_samples', 'use_taa_reprojection',
                         'use_raytracing', 'use_shadow_jitter_viewport'):
                _prop_if(box, eevee, name)
        else:
            box.label(text='Select Cycles or EEVEE to show its controls')
        output = layout.box()
        output.label(text='Output')
        row = output.row(align=True)
        row.prop(scene.render, 'resolution_x', text='Width')
        row.prop(scene.render, 'resolution_y', text='Height')
        output.prop(scene.render, 'resolution_percentage')
        row = output.row(align=True)
        row.prop(scene, 'frame_start')
        row.prop(scene, 'frame_end')
        output.prop(scene.render, 'filepath', text='Save To')
        output.prop(scene.render.image_settings, 'file_format')
        row = layout.row()
        row.operator_context = 'INVOKE_DEFAULT'
        row.operator('render.render', text='Render Image', icon='RENDER_STILL')
        row.operator('render.render', text='Render Animation', icon='RENDER_ANIMATION').animation = True
        command = layout.operator('blender_toolbar.run_popup_action', text='Full Render Properties')
        command.action, command.viewport_id = 'FULL_RENDER_PROPERTIES', self.viewport_id
        layout.label(text='Changes apply directly to this scene.')

    @floating.close_on_finish
    def execute(self, context):
        return {'FINISHED'}


class BLENDERTOOLBAR_PG_material_entry(bpy.types.PropertyGroup):
    is_world: bpy.props.BoolProperty()
    material_id: bpy.props.StringProperty()
    linked: bpy.props.BoolProperty()
    has_nodes: bpy.props.BoolProperty()
    object_count: bpy.props.IntProperty()


class BLENDERTOOLBAR_UL_scene_materials(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.label(text=item.name, icon='WORLD' if item.is_world else 'MATERIAL')
        usage = 'Scene' if item.is_world else f'{item.object_count} ' + ('object' if item.object_count == 1 else 'objects')
        layout.label(text=usage)
        layout.label(text='Linked' if item.linked else 'Local')
        layout.label(text='Nodes' if item.has_nodes else 'No node graph')

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        flags = [self.bitflag_filter_item if not self.filter_name or (
            self.filter_name.casefold() in item.name.casefold()) else 0
                 for item in items]
        return flags, []


def _refresh_materials(self, context):
    self.entries.clear()
    world = context.scene.world
    if world is not None:
        item = self.entries.add()
        item.name, item.material_id = f'World: {world.name}', str(world.as_pointer())
        item.is_world = True
        item.linked, item.has_nodes = world.library is not None, world.node_tree is not None
    for material, count in scene_materials(context.scene, self.include_unused):
        item = self.entries.add()
        item.name, item.material_id, item.object_count = material.name, str(material.as_pointer()), count
        item.linked, item.has_nodes = material.library is not None, material.node_tree is not None
    self.selected = min(self.selected, max(0, len(self.entries) - 1))


class BLENDERTOOLBAR_OT_open_material_nodes(bpy.types.Operator):
    bl_idname = 'blender_toolbar.open_material_nodes'
    bl_label = 'Open Shader Nodes'
    is_world: bpy.props.BoolProperty()
    material_id: bpy.props.StringProperty()
    viewport_id: bpy.props.StringProperty()

    def execute(self, context):
        try:
            error = open_material_graph(context, self.material_id, self.viewport_id, is_world=self.is_world)
        except (RuntimeError, TypeError, ValueError) as failure:
            error = str(failure)
        if error:
            self.report({'WARNING'}, error)
            return {'CANCELLED'}
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_scene_materials(bpy.types.Operator):
    bl_idname = 'blender_toolbar.scene_materials'
    bl_label = 'Scene Materials and Nodes'
    entries: bpy.props.CollectionProperty(type=BLENDERTOOLBAR_PG_material_entry)
    selected: bpy.props.IntProperty(default=0)
    include_unused: bpy.props.BoolProperty(name='Include Materials Unused in This Scene', update=_refresh_materials)
    viewport_id: bpy.props.StringProperty(options={'HIDDEN'})

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        self.viewport_id = floating.source_area_id(context)
        _refresh_materials(self, context)
        return floating.show(self, context, width=640, confirm_text='Close')

    def draw(self, context):
        layout = self.layout
        layout.prop(self.properties, 'include_unused')
        layout.template_list('BLENDERTOOLBAR_UL_scene_materials', '', self.properties, 'entries', self.properties, 'selected', rows=8)
        if not self.entries:
            layout.label(text='No World or object materials in this scene.')
        if 0 <= self.selected < len(self.entries):
            material = self.entries[self.selected]
            if material is not None:
                row = layout.row()
                row.enabled = material.has_nodes
                shader_type = 'World' if material.is_world else 'Material'
                command = row.operator('blender_toolbar.open_material_nodes',
                                       text=f'Open Selected {shader_type} Node Graph',
                                       icon='WORLD' if material.is_world else 'NODE_MATERIAL')
                command.is_world = material.is_world
                command.material_id, command.viewport_id = material.material_id, self.viewport_id
                if material.linked:
                    layout.label(text=f'Linked {shader_type.lower()}. Editing may be restricted.')
                if not material.has_nodes:
                    layout.label(text=f'This {shader_type.lower()} has no node graph. Enable nodes in {shader_type} Properties.')
        row = layout.row()
        row.enabled = context.active_object is not None
        command = row.operator('blender_toolbar.run_popup_action', text='Active Object Material Properties')
        command.action, command.viewport_id = 'MATERIAL_PROPERTIES', self.viewport_id

    @floating.close_on_finish
    def execute(self, context):
        return {'FINISHED'}


CLASSES = (BLENDERTOOLBAR_OT_render_controls, BLENDERTOOLBAR_PG_material_entry,
           BLENDERTOOLBAR_UL_scene_materials, BLENDERTOOLBAR_OT_open_material_nodes,
           BLENDERTOOLBAR_OT_scene_materials)
