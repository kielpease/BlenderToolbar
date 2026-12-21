"""Dispatch supported mesh actions in the toolbar's window."""

import bpy

from dataclasses import dataclass, field, replace
from zlib import crc32

from ..integrations.spline_maker import unavailable_reason
from .viewports import resolve_viewport
from . import floating


@dataclass(frozen=True)
class Action:
    number: int
    label: str
    description: str
    operator: str
    icon: str = "CUBE"
    mode: str | None = None
    execution: str = "EXEC_DEFAULT"
    properties: dict = field(default_factory=dict)
    properties_context: str | None = None
    provider: str | None = None
    native_icon: str = "MESH_CUBE"
    undo_step: bool = False
    context: str = 'VIEW_3D'
    menu_id: str = ''
    panel: bool = False


_TOOLS = {"space_type": "VIEW_3D"}
ACTIONS = {
    "ADD_CUBE": Action(0, "Add Cube", "Add a cube at the 3D cursor", "mesh.primitive_cube_add", undo_step=True, context='CURRENT_EDITOR'),
    "EXTRUDE": Action(1, "Extrude Region Tool", "Activate the Extrude Region gizmo", "wm.tool_set_by_id",
                      "EXTRUDE", "EDIT_MESH", properties={**_TOOLS, "name": "builtin.extrude_region"}),
    "ADD_UV_SPHERE": Action(2, "Add UV Sphere", "Add a sphere at the 3D cursor", "mesh.primitive_uv_sphere_add", icon="SPHERE", native_icon="MESH_UVSPHERE", undo_step=True, context='CURRENT_EDITOR'),
    "ADD_CYLINDER": Action(3, "Add Cylinder", "Add a cylinder at the 3D cursor", "mesh.primitive_cylinder_add", icon="CYLINDER", native_icon="MESH_CYLINDER", undo_step=True, context='CURRENT_EDITOR'),
    "ADD_PLANE": Action(4, "Add Plane", "Drag to size a plane in the viewport", "blender_toolbar.drag_surface",
                        "PLANE", "OBJECT", "INVOKE_DEFAULT", properties={'shape': 'PLANE'}, native_icon="MESH_PLANE"),
    "MOVE_TOOL": Action(5, "Translate", "Activate the Move gizmo", "wm.tool_set_by_id",
                        "MOVE", properties={**_TOOLS, "name": "builtin.move"}, native_icon="TRANSFORM_MOVE"),
    "ROTATE_TOOL": Action(6, "Rotate Tool", "Activate the Rotate gizmo", "wm.tool_set_by_id",
                          "ROTATE", properties={**_TOOLS, "name": "builtin.rotate"}, native_icon="TRANSFORM_ROTATE"),
    "SCALE_TOOL": Action(7, "Scale Tool", "Activate the Scale gizmo", "wm.tool_set_by_id",
                         "SCALE", properties={**_TOOLS, "name": "builtin.scale"}, native_icon="TRANSFORM_SCALE"),
    "BEVEL": Action(8, "Bevel", "Interactively bevel selected edges in Mesh Edit Mode", "mesh.bevel",
                    "BEVEL", "EDIT_MESH", "INVOKE_DEFAULT"),
    "INSET": Action(9, "Inset Faces", "Interactively inset selected faces in Mesh Edit Mode", "mesh.inset",
                    "INSET", "EDIT_MESH", "INVOKE_DEFAULT"),
    "ADD_SPLINE": Action(10, "Draw Spline", "Draw with the optional Spline Maker tool", "spline_maker.draw_spline",
                         "SPLINE", execution="INVOKE_DEFAULT", provider="spline_maker", native_icon="CURVE_BEZCURVE"),
    "CONVERT_MESH": Action(11, "Convert to Mesh", "Convert selected objects to mesh in Object Mode", "object.convert",
                           "MESH", "OBJECT", properties={"target": "MESH"}, native_icon="OUTLINER_OB_MESH", undo_step=True),
    "MATERIALS": Action(12, "Materials", "Browse scene materials and their node graphs", "blender_toolbar.scene_materials",
                        "MATERIAL", execution='INVOKE_DEFAULT', native_icon="MATERIAL", panel=True, context='WINDOW'),
    "RENDER_SETTINGS": Action(13, "Render Settings", "Relevant Cycles and EEVEE scene controls", "renderview_pro.open_render_settings",
                              "RENDER_SETTINGS", execution='INVOKE_DEFAULT', provider='renderview_pro',
                              native_icon="RENDER_STILL", panel=True, context='WINDOW'),
    "VIEWPORT": Action(14, "3D Viewport Window", "Open an interactive floating 3D Viewport", "",
                       "VIEWPORT", properties_context="VIEW_3D", native_icon="VIEW3D", context='WINDOW'),
    "UNDO": Action(15, "Undo", "Undo the last Blender operation", "ed.undo", "UNDO", native_icon="LOOP_BACK"),
    "REDO": Action(16, "Redo", "Redo the last undone Blender operation", "ed.redo", "REDO", native_icon="LOOP_FORWARDS"),
    "RENAME_SELECTED": Action(17, "Rename Selected", "Rename the selected editable objects", "blender_toolbar.rename_selected",
                              "RENAME", "OBJECT", "INVOKE_DEFAULT", native_icon="GREASEPENCIL", context='CURRENT_EDITOR'),
    "LOCK_TRANSLATION": Action(18, "Lock All Transforms", "Lock all location, rotation and scale axes for selected editable objects",
                               "blender_toolbar.set_location_lock", "LOCK", "OBJECT", properties={"locked": True}, native_icon="LOCKED", undo_step=True),
    "UNLOCK_TRANSLATION": Action(19, "Unlock All Transforms", "Unlock all location, rotation and scale axes for selected editable objects",
                                 "blender_toolbar.set_location_lock", "UNLOCK", "OBJECT", properties={"locked": False}, native_icon="UNLOCKED", undo_step=True),
    'RENDER_CONTROLS': Action(20, 'Render Settings', 'Cycles and EEVEE settings for the current scene',
                              'renderview_pro.open_render_settings', 'RENDER_SETTINGS', execution='INVOKE_DEFAULT',
                              provider='renderview_pro', panel=True, context='WINDOW'),
    'SCENE_MATERIALS': Action(21, 'Materials', 'Browse scene materials and open their node graphs',
                             'blender_toolbar.scene_materials', 'MATERIAL', execution='INVOKE_DEFAULT', panel=True, context='WINDOW'),
    'MATERIAL_PROPERTIES': Action(22, 'Full Material Properties', 'Open all material settings in a floating Properties editor',
                                  '', 'MATERIAL', properties_context='MATERIAL', context='WINDOW'),
    'FULL_RENDER_PROPERTIES': Action(23, 'Native Render Properties', 'Open all render settings in a floating Properties editor',
                                    '', 'RENDER_SETTINGS', properties_context='RENDER', context='WINDOW'),
    'ADD_CAMERA': Action(24, 'Add Camera', 'Add a camera at the 3D cursor', 'object.camera_add',
                         'CAMERA_DATA', 'OBJECT', native_icon='CAMERA_DATA', undo_step=True, context='CURRENT_EDITOR'),
    'ADD_AREA_LIGHT': Action(25, 'Add Area Light', 'Add a rectangular Area Light at the 3D cursor',
                             'blender_toolbar.add_area_light', 'AREA_LIGHT', 'OBJECT', native_icon='LIGHT_AREA', undo_step=True, context='CURRENT_EDITOR'),
    'ADD_RECTANGLE_CURVE': Action(26, 'Add Rectangle Curve', 'Drag to size a closed rectangle curve in the viewport',
                                  'blender_toolbar.drag_surface', 'RECTANGLE', 'OBJECT', 'INVOKE_DEFAULT',
                                  properties={'shape': 'RECTANGLE'}, native_icon='CURVE_DATA'),
    'ADD_BOOLEAN_MODIFIER': Action(27, 'Add Boolean Modifier', 'Add a Boolean modifier to the active selected mesh',
                                   'object.modifier_add', 'BOOLEAN', 'OBJECT', properties={'type': 'BOOLEAN'},
                                   native_icon='MODIFIER', undo_step=True, context='CURRENT_EDITOR'),
    'JOIN_OBJECTS': Action(28, 'Join Selected Objects', 'Join selected compatible objects into the active object',
                           'object.join', 'JOIN', 'OBJECT', undo_step=True, context='CURRENT_EDITOR'),
    'SEPARATE_MESH_SELECTION': Action(29, 'Separate Mesh Selection', 'Move selected mesh geometry to a new object',
                                      'mesh.separate', 'SEPARATE', 'EDIT_MESH', properties={'type': 'SELECTED'},
                                      undo_step=True),
    'SEPARATE_CURVE_SELECTION': Action(30, 'Separate Curve Selection', 'Move selected curve segments to a new object',
                                       'curve.separate', 'SEPARATE', 'EDIT_CURVE', undo_step=True),
    'OPEN_PREFERENCES': Action(31, 'Open Blender Preferences', 'Open the native Blender Preferences window',
                               'screen.userpref_show', 'PREFERENCES', execution='INVOKE_DEFAULT',
                               native_icon='PREFERENCES', context='WINDOW', panel=True),
    'LINK_PARENT': Action(32, 'Link Objects (Set Parent)', 'Parent the other selected objects to the active object',
                          'object.parent_set', 'LINK', 'OBJECT', properties={'type': 'OBJECT', 'keep_transform': True},
                          native_icon='LINKED', undo_step=True, context='CURRENT_EDITOR'),
    'UNLINK_PARENT': Action(33, 'Unlink Objects (Clear Parent)', 'Clear selected objectsÃ¢â‚¬â„¢ parents and keep world transforms',
                            'object.parent_clear', 'UNLINK', 'OBJECT', properties={'type': 'CLEAR_KEEP_TRANSFORM'},
                            native_icon='UNLINKED', undo_step=True, context='CURRENT_EDITOR'),
    'ADD_BOX_TOOL': Action(34, 'Add Box Tool', 'Drag a base, then set its height in the viewport',
                           'wm.tool_set_by_id', 'CUBE', properties={**_TOOLS, 'name': 'builtin.primitive_cube_add'}),
    'ADD_SPHERE_TOOL': Action(35, 'Add UV Sphere Tool', 'Place and size a UV sphere in the viewport',
                              'wm.tool_set_by_id', 'SPHERE', properties={**_TOOLS, 'name': 'builtin.primitive_uv_sphere_add'},
                              native_icon='MESH_UVSPHERE'),
    'INSET_TOOL': Action(36, 'Inset Faces Tool', 'Activate the Inset Faces gizmo',
                         'wm.tool_set_by_id', 'INSET', 'EDIT_MESH', properties={**_TOOLS, 'name': 'builtin.inset_faces'}),
    'BEVEL_TOOL': Action(37, 'Bevel Tool', 'Activate the Bevel gizmo',
                         'wm.tool_set_by_id', 'BEVEL', 'EDIT_MESH', properties={**_TOOLS, 'name': 'builtin.bevel'}),
    'ISOLATE_SELECTION': Action(38, 'Isolate Selection', 'Toggle Local View for the selected objects',
                                'view3d.localview', 'ISOLATE', 'OBJECT', native_icon='HIDE_OFF'),
    'ADD_MIRROR_MODIFIER': Action(39, 'Add Mirror Modifier', 'Add an X-axis Mirror modifier to the active mesh',
                                 'object.modifier_add', 'MIRROR', 'OBJECT', properties={'type': 'MIRROR'},
                                 native_icon='MOD_MIRROR', undo_step=True, context='CURRENT_EDITOR'),
    'TOGGLE_EDIT_MODE': Action(40, 'Toggle Edit Mode', 'Switch between Object and Edit Mode',
                               'object.editmode_toggle', 'EDITMODE_HLT', native_icon='EDITMODE_HLT',
                               undo_step=True, context='CURRENT_EDITOR'),
    'SELECT_VERTICES': Action(41, 'Vertex Select', 'Switch to vertex selection in Mesh Edit Mode',
                              'mesh.select_mode', 'VERTEX_SELECT', 'EDIT_MESH', properties={'type': 'VERT'},
                              native_icon='VERTEXSEL', undo_step=True),
    'SELECT_EDGES': Action(42, 'Edge Select', 'Switch to edge selection in Mesh Edit Mode',
                           'mesh.select_mode', 'EDGE_SELECT', 'EDIT_MESH', properties={'type': 'EDGE'},
                           native_icon='EDGESEL', undo_step=True),
    'SELECT_FACES': Action(43, 'Face Select', 'Switch to face selection in Mesh Edit Mode',
                           'mesh.select_mode', 'FACE_SELECT', 'EDIT_MESH', properties={'type': 'FACE'},
                           native_icon='FACESEL', undo_step=True),
    'OPEN_FILE': Action(44, 'Open File', 'Open a Blender file using the native file browser',
                        'wm.open_mainfile', 'FILE_FOLDER', execution='INVOKE_DEFAULT',
                        native_icon='FILE_FOLDER', context='CURRENT_EDITOR', panel=True),
    'ADD_PLANE_AT_CURSOR': Action(45, 'Add Plane at Cursor', 'Add a plane at the 3D cursor',
                                  'mesh.primitive_plane_add', 'PLANE', native_icon='MESH_PLANE',
                                  undo_step=True, context='CURRENT_EDITOR'),
    'ADD_RECTANGLE_AT_CURSOR': Action(46, 'Add Rectangle Curve at Cursor', 'Add a closed rectangle at the 3D cursor',
                                      'blender_toolbar.add_rectangle_curve', 'RECTANGLE', 'OBJECT',
                                      native_icon='CURVE_DATA', undo_step=True, context='CURRENT_EDITOR'),
    'SAVE_FILE': Action(47, 'Save File', 'Save the current Blender file or ask where to save a new file',
                        'wm.save_mainfile', 'SAVE', execution='INVOKE_DEFAULT',
                        properties={'show_save_modified_images_dialog': True},
                        native_icon='FILE_TICK', context='CURRENT_EDITOR', panel=True),
}
for number, (shape, label, icon) in enumerate((
    ('CUBE', 'Box', 'CUBE'), ('UV_SPHERE', 'UV Sphere', 'SPHERE'),
    ('CYLINDER', 'Cylinder', 'CYLINDER'), ('PLANE', 'Plane', 'PLANE'),
    ('RECTANGLE', 'Rectangle Curve', 'RECTANGLE'), ('CONE', 'Cone', 'CONE'),
    ('ICO_SPHERE', 'Icosphere', 'SPHERE'), ('MESH_CIRCLE', 'Mesh Circle', 'SPHERE'),
    ('CURVE_CIRCLE', 'Curve Circle', 'SPLINE'), ('TUBE', 'Tube', 'TUBE'),
), start=48):
    drag = shape in {'CUBE', 'UV_SPHERE', 'PLANE', 'CYLINDER', 'CONE', 'TUBE', 'RECTANGLE'}
    ACTIONS[f'ADD_PARAMETRIC_{shape}'] = Action(
        number, f'Add Parametric {label}', 'Create with editable Geometry Nodes modifier settings',
        'blender_parametric_primitives.draw' if drag else 'blender_parametric_primitives.add',
        icon, 'OBJECT', 'INVOKE_DEFAULT' if drag else 'EXEC_DEFAULT',
        properties={'shape': shape}, provider='parametric_primitives',
        undo_step=not drag, context='VIEW_3D' if drag else 'CURRENT_EDITOR')
ACTIONS['ORIGIN_CENTER_OF_MASS'] = Action(
    58, 'Origin to Center of Mass', 'Move the origin to the surface center of mass and keep the geometry in place',
    'object.origin_set', 'PIVOT_CURSOR', 'OBJECT', properties={'type': 'ORIGIN_CENTER_OF_MASS'},
    native_icon='PIVOT_CURSOR', undo_step=True, context='CURRENT_EDITOR')
ACTIONS['OPEN_RENDERVIEW'] = Action(
    59, 'Open RenderView Frame Buffer', 'Open the RenderView PRO frame buffer',
    'renderview_pro.open', 'RENDERVIEW', execution='INVOKE_DEFAULT',
    provider='renderview_pro', native_icon='RENDER_RESULT', context='WINDOW', panel=True)

_MESH_SELECTION_MODES = {'SELECT_VERTICES': (True, False, False),
                         'SELECT_EDGES': (False, True, False),
                         'SELECT_FACES': (False, False, True)}
ACTION_ALIASES = {'RENDER_CONTROLS': 'RENDER_SETTINGS', 'SCENE_MATERIALS': 'MATERIALS'}
ACTION_ITEMS = tuple(
    (identifier, action.label, action.description, action.number)
    for identifier, action in ACTIONS.items()
)
BASE_ACTIONS = dict(ACTIONS)
MENUS = {}
_action_items = ACTION_ITEMS
_picker_items = tuple(item for item in _action_items if item[0] not in ACTION_ALIASES)


def action_items(_self=None, _context=None):
    """Return long-lived enum entries with stable numbers for portable action IDs."""
    return _action_items


def action_picker_items(_self=None, _context=None):
    return _picker_items


def configure_custom(commands=(), menus=()):
    """Compile already validated declarative commands; never execute while loading."""
    global _action_items, _picker_items
    compiled = dict(BASE_ACTIONS)
    for command in commands:
        key = command['id']
        # Saved custom actions may still point at the bundled implementation.
        # Keep their IDs/layouts while routing them through RenderView PRO.
        render_settings_binding = command['operator'] == 'blender_toolbar.render_controls'
        compiled[key] = Action(1000 + (crc32(key.encode()) & 0x3fffffff), command['label'],
                               f"Run {command['operator']}",
                               'renderview_pro.open_render_settings' if render_settings_binding else command['operator'],
                               command['icon'],
                               execution='INVOKE_DEFAULT' if render_settings_binding else command['execution'],
                               properties={} if render_settings_binding else command['properties'],
                               provider='renderview_pro' if render_settings_binding else None,
                               context='WINDOW' if render_settings_binding else command['context'],
                               undo_step=False if render_settings_binding else command.get('undo_step', False),
                               panel=render_settings_binding)
        if (command['label'].strip().casefold() == 'save'
                and command['operator'] == 'wm.save_mainfile' and not command['properties']):
            # Older layouts built a plain Save action before the native action existed.
            original = compiled[key]
            compiled[key] = replace(BASE_ACTIONS['SAVE_FILE'], number=original.number,
                                    label=original.label, icon=original.icon)
    for menu in menus:
        key = menu['id']
        compiled[key] = Action(1000 + (crc32(key.encode()) & 0x3fffffff), menu['label'],
                               'Open your custom menu', '', 'VIEWPORT', menu_id=key)
    if len({entry.number for entry in compiled.values()}) != len(compiled):
        raise ValueError('Action enum identifier collision')
    ACTIONS.clear()
    ACTIONS.update(compiled)
    MENUS.clear()
    MENUS.update((menu['id'], menu) for menu in menus)
    _action_items = tuple((key, ('Menu: ' if entry.menu_id else '') + entry.label,
                           entry.description, entry.number) for key, entry in ACTIONS.items())
    _picker_items = tuple(item for item in _action_items if item[0] not in ACTION_ALIASES)


def operator_properties_error(rna, properties):
    """Validate JSON property values against RNA before invocation."""
    for key, value in properties.items():
        prop = rna.properties.get(key)
        if prop is None or prop.is_readonly or key == 'rna_type':
            return f'Unknown or read-only operator property: {key}'
        values = value if getattr(prop, 'is_array', False) else [value]
        if getattr(prop, 'is_array', False) and (type(value) is not list or len(value) != prop.array_length):
            return f'{key} requires {prop.array_length} values'
        if prop.type == 'ENUM':
            choices = {item.identifier for item in prop.enum_items}
            if prop.is_enum_flag:
                if type(value) is not list or not all(type(v) is str and v in choices for v in value):
                    return f'Invalid enum flag value: {key}'
            elif type(value) is not str or value not in choices:
                return f'Invalid enum value: {key}'
        elif prop.type in {'BOOLEAN', 'INT', 'FLOAT', 'STRING'}:
            for item in values:
                valid = (type(item) is bool if prop.type == 'BOOLEAN' else
                         type(item) is int if prop.type == 'INT' else
                         type(item) in (int, float) if prop.type == 'FLOAT' else type(item) is str)
                if not valid:
                    return f'Wrong value type for {key}'
                if prop.type in {'INT', 'FLOAT'} and not prop.hard_min <= item <= prop.hard_max:
                    return f'Value outside allowed range for {key}'
        else:
            return f'{key} is not a supported portable scalar/enum/vector property'
    return None


def resolve_operator(entry: Action):
    """Resolve and inspect an operator lazily without importing external add-ons."""
    if entry.provider == "spline_maker":
        reason = unavailable_reason()
        if reason:
            return None, reason
    from ..integrations.standalone_tools import registered_operator
    operator = registered_operator(entry.operator)
    if operator is None:
        namespace, name = entry.operator.split(".")
        operator = getattr(getattr(bpy.ops, namespace), name)
    try:
        rna = operator.get_rna_type()
    except (AttributeError, KeyError, RuntimeError):
        if entry.provider == 'parametric_primitives':
            return None, 'Install and enable Parametric Primitives to use this toolbar action'
        if entry.provider == 'renderview_pro':
            return None, 'Install and enable RenderView PRO'
        return None, f"{entry.label} is unavailable; its operator is not registered"
    error = operator_properties_error(rna, entry.properties)
    if error:
        return None, f"{entry.label}: {error}"
    return operator, None


def action_error(context, entry: Action) -> str | None:
    """Check availability in the intended viewport immediately before execution."""
    if entry.menu_id:
        return None
    if entry.properties_context:
        if entry.properties_context == "MATERIAL" and context.active_object is None:
            return "Select an object to open Material Properties"
        return None
    if entry.mode is not None and context.mode != entry.mode:
        mode = {'EDIT_MESH': 'Mesh Edit', 'EDIT_CURVE': 'Curve Edit'}.get(
            entry.mode, entry.mode.replace('_', ' ').title())
        return f"{entry.label} requires {mode} Mode"
    if entry.operator == 'object.join':
        active = context.active_object
        selected = context.selected_editable_objects
        if active is None or active not in selected or not any(
                obj != active and obj.type == active.type for obj in selected):
            return 'Select at least two editable objects of the same type, with one active'
    if entry.operator == 'object.convert':
        active = context.active_object
        if active is None or active not in context.selected_editable_objects:
            return 'Select an editable active object to convert to mesh'
    if entry is BASE_ACTIONS['LINK_PARENT']:
        active = context.active_object
        selected = context.selected_editable_objects
        if active is None or active not in selected or len(selected) < 2:
            return 'Select the children first, then select the intended parent last'
        ancestor = active.parent
        while ancestor is not None:
            if ancestor in selected:
                return 'The active parent is already a descendant of a selected object'
            ancestor = ancestor.parent
    if entry is BASE_ACTIONS['UNLINK_PARENT'] and not any(
            obj.parent is not None for obj in context.selected_editable_objects):
        return 'Select one or more child objects that have a parent'
    if entry.operator == 'object.modifier_add' and entry.properties.get('type') == 'BOOLEAN':
        active = context.active_object
        if active is None or active.type != 'MESH' or active not in context.selected_editable_objects:
            return 'Select an editable mesh as the active object to add a Boolean modifier'
    operator, error = resolve_operator(entry)
    if error:
        return error
    if not operator.poll():
        if entry.provider == 'renderview_pro':
            return 'Install and enable RenderView PRO'
        return f"{entry.label} is unavailable for the current selection in the target viewport"
    return None


def open_editor(context, editor_context: str) -> str | None:
    """Duplicate the target area into a floating editor, preserving the source area."""
    if bpy.app.background:
        return "Floating editors require an interactive Blender window"
    previous = {window.as_pointer() for window in context.window_manager.windows}
    if not bpy.ops.screen.area_dupli.poll():
        return "Blender cannot open a floating editor from this area"
    result = bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
    if 'FINISHED' not in result:
        return "Blender did not open the floating editor"
    window = next((window for window in context.window_manager.windows
                   if window.as_pointer() not in previous), None)
    if window is None:
        return "Blender did not expose the new editor window"
    area = window.screen.areas[0]
    area.type = 'VIEW_3D' if editor_context == 'VIEW_3D' else 'PROPERTIES'
    if editor_context != 'VIEW_3D':
        area.spaces.active.context = editor_context
    area.tag_redraw()
    return None


def execute_command(context, entry: Action, record_undo: bool):
    """Preserve one explicit undo step for synchronous edits nested in the mouse handler."""
    operator, error = resolve_operator(entry)
    if error:
        raise RuntimeError(error)
    properties = dict(entry.properties)
    for key, prop in operator.get_rna_type().properties.items():
        if key in properties and prop.type == 'ENUM' and prop.is_enum_flag:
            properties[key] = set(properties[key])
    result = operator(entry.execution, **properties)
    # Blender does not add nested synchronous operators to undo history from
    # this handler. Only declared data edits get a step; modal tools, dialogs,
    # navigation, undo/redo, and editor windows keep their own native behavior.
    if (record_undo and entry.undo_step and 'FINISHED' in result
            and context.preferences.edit.use_global_undo and bpy.ops.ed.undo_push.poll()):
        bpy.ops.ed.undo_push(message=entry.label)
    if entry.operator == 'object.modifier_add' and 'FINISHED' in result:
        show_active_modifier(context)
    return result


def show_active_modifier(context):
    """Reveal the newly added modifier in local or floating Properties."""
    obj = context.active_object
    if bpy.app.background or obj is None or not obj.modifiers:
        return
    modifier = obj.modifiers[-1]
    obj.modifiers.active = modifier
    modifier.show_expanded = True
    area = next((area for area in context.screen.areas if area.type == 'PROPERTIES'
                 and area.spaces.active.pin_id in (None, obj)), None)
    if area is not None:
        area.spaces.active.context = 'MODIFIER'
        area.tag_redraw()
    else:
        source = next((a for a in context.screen.areas
                       if a.type == 'VIEW_3D' and any(r.type == 'WINDOW' for r in a.regions)), None)
        if source is None:
            source = context.area
        if source is not None:
            region = next((r for r in source.regions if r.type == 'WINDOW'), None)
            if region is not None:
                with context.temp_override(area=source, region=region):
                    error = open_editor(context, 'MODIFIER')
                if error:
                    print(f'BlenderToolbar: {error}')


def run_action(context, window_x: int, action: str, popup: bool = False, record_undo: bool = False) -> str | None:
    """Run an action, open its editor, or show its command popup in the target viewport."""
    entry = ACTIONS.get(action)
    if entry is None:
        return "This toolbar action is unavailable"
    if entry.context == 'CURRENT_EDITOR':
        return dispatch_action(context, action, popup, record_undo)
    if entry.context == 'WINDOW':
        # Scene/editor windows need an area only to create their native frame.
        # Choosing a presentation host must not require or change a modeling target.
        areas = [(area, next((r for r in area.regions if r.type == 'WINDOW'), None))
                 for area in context.screen.areas]
        areas = [(area, region) for area, region in areas if region is not None]
        if not areas:
            return 'This window has no editor area available to open the panel'
        area, region = max(areas, key=lambda pair: pair[0].width * pair[0].height)
        with context.temp_override(area=area, region=region):
            return dispatch_action(context, action, popup, record_undo)
    target, error = resolve_viewport(context)
    if error:
        return error
    viewport, region = target
    with context.temp_override(area=viewport, region=region):
        return dispatch_action(context, action, popup, record_undo)


def dispatch_action(context, action: str, popup: bool = False, record_undo: bool = False) -> str | None:
    """Dispatch only inside an already resolved context; do not retarget popup commands."""
    entry = ACTIONS.get(action)
    if entry is None:
        return 'This toolbar action is unavailable'
    error = action_error(context, entry)
    if error:
        return error
    try:
        if entry.menu_id:
            bpy.ops.blender_toolbar.custom_menu('INVOKE_DEFAULT', menu_id=entry.menu_id,
                                               viewport_id=str(context.area.as_pointer()))
            return None
        if entry.properties_context:
            return open_editor(context, entry.properties_context)
        if popup and not entry.panel:
            result = bpy.ops.blender_toolbar.action_popup('INVOKE_DEFAULT', action=action,
                                                          viewport_id=str(context.area.as_pointer()))
        else:
            selection_mode = _MESH_SELECTION_MODES.get(action)
            if selection_mode is not None and selection_mode == tuple(context.scene.tool_settings.mesh_select_mode):
                return None
            operator, error = resolve_operator(entry)
            if error:
                return error
            result = execute_command(context, entry, record_undo)
    except (RuntimeError, TypeError, ValueError) as error:
        return f"{entry.label}: {error}"
    if not result.intersection({'FINISHED', 'RUNNING_MODAL', 'INTERFACE'}):
        return f"{entry.label} did not complete"
    return None


def run_in_viewport(context, viewport_id: str, action: str, record_undo: bool = False) -> str | None:
    """Resolve a popup's viewport in its source window and recheck its command."""
    try:
        from_panel = floating.is_panel(context)
        with floating.invocation_context(context, viewport_id) as source:
            area_id = str(source.area.as_pointer()) if from_panel else viewport_id
            return _run_in_source(source, area_id, action, record_undo)
    except ValueError as error:
        return str(error)


def _run_in_source(context, viewport_id, action, record_undo):
    entry = ACTIONS.get(action)
    if entry is None:
        return "This command is unavailable"
    viewport = next((area for area in context.screen.areas
                     if str(area.as_pointer()) == viewport_id
                     and (area.type == 'VIEW_3D' or entry.context in {'CURRENT_EDITOR', 'WINDOW'})), None)
    if viewport is None:
        return "The popup's target viewport is no longer available"
    region = next((region for region in viewport.regions if region.type == 'WINDOW'), None)
    if region is None:
        return "The target viewport has no window region"
    with context.temp_override(area=viewport, region=region):
        return dispatch_action(context, action, record_undo=record_undo)
