"""Run with Blender --background --factory-startup --python-exit-code 1 --python tests/blender_runtime.py."""

from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import bpy
import addon_utils

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
module = addon_utils.enable('blender_toolbar', default_set=True)
assert module.bl_info['version'] == (1, 0, 11)
from blender_toolbar import registration
from blender_toolbar.icons import native as native_icons
from blender_toolbar.actions import viewports, viewport_focus, materials
from blender_toolbar.ui import settings
from blender_toolbar.actions.mesh_actions import ACTIONS, resolve_operator, run_action, run_in_viewport
from blender_toolbar.preferences.buttons import get_preferences, initialize
from blender_toolbar.ui.text_host import is_toolbar
from blender_toolbar.ui import text_host, tooltips


# The reserved overflow control must never overlap a visible button.
buttons = (
    ("", "ADD_CUBE", "CUBE", False, "BUTTON"),
    ("Group", "", "", False, "SEPARATOR"),
    ("", "ADD_CUBE", "CUBE", True, "BUTTON"),
)
region = SimpleNamespace(width=120, height=40)
layout_context = SimpleNamespace(region=region, preferences=SimpleNamespace(
    system=SimpleNamespace(ui_scale=1.0)))
with patch.object(text_host, 'configured_buttons', return_value=buttons), \
        patch.object(text_host, 'current_layout', return_value=None):
    visible, hidden = text_host._toolbar_layout(layout_context)
    assert [item[0] for item in visible] == [None, 'ADD_CUBE', 'OVERFLOW']
    assert hidden == buttons[1:]
    assert visible[-2][4][2] < visible[-1][4][0]
    region.width = 250
    visible, hidden = text_host._toolbar_layout(layout_context)
    assert [item[0] for item in visible] == [None, 'ADD_CUBE', 'SEPARATOR', 'ADD_CUBE']
    assert not hidden

with patch.object(text_host, 'run_action', return_value=None) as dispatch:
    assert bpy.ops.blender_toolbar.overflow_action(action='ADD_CUBE', popup=True) == {'FINISHED'}
    assert dispatch.call_args.args[2:] == ('ADD_CUBE', True)
    assert dispatch.call_args.kwargs == {'record_undo': True}


def owned_keymaps():
    config = bpy.context.window_manager.keyconfigs.addon
    return [] if config is None else [item for keymap in config.keymaps
                                      for item in keymap.keymap_items
                                      if item.idname.startswith('blender_toolbar.')]


for _ in range(3):
    # Disable must also cancel help while a hover timer is pending.
    tooltips._pending = tooltips.HoverHelp(0, 0, 0, 0, (0, 0, 1, 1), 0, 0,
                                         ('Pending help',), 0)
    bpy.app.timers.register(tooltips._reveal, first_interval=30)
    materials._fit_jobs[0] = {'area': 0, 'tree': 0, 'attempts': 0}
    bpy.app.timers.register(materials._frame_graphs, first_interval=30)
    addon_utils.disable('blender_toolbar', default_set=True)
    assert registration._resources is None
    assert native_icons.resource_counts() == (0, 0, 0, 0)
    assert not owned_keymaps()
    assert tooltips.clear not in bpy.app.handlers.load_pre
    assert tooltips._pending is None
    assert not bpy.app.timers.is_registered(tooltips._reveal)
    assert not materials._fit_jobs and not materials._graph_labels
    assert not bpy.app.timers.is_registered(materials._frame_graphs)
    assert settings.draw_material_header not in getattr(bpy.types.NODE_HT_header.draw, '_draw_funcs', ())
    assert viewports.clear_targets not in bpy.app.handlers.load_post
    assert viewport_focus.on_load not in bpy.app.handlers.load_pre
    addon_utils.enable('blender_toolbar', default_set=True)
    assert len([handler for handler in bpy.app.handlers.load_post if handler is viewports.clear_targets]) == 1
    assert not native_icons.errors(), native_icons.errors()
    assert native_icons.resource_counts()[:2] == (0, 61)
    if bpy.context.window_manager.keyconfigs.addon:
        assert len(owned_keymaps()) == 20
        focus = next(item for item in owned_keymaps() if item.idname == 'blender_toolbar.viewport_focus')
        preferences = get_preferences(bpy.context)
        assert focus.type == 'SPACE' and focus.active
        preferences.viewport_focus_spacebar = False
        assert not focus.active
        preferences.viewport_focus_spacebar = True
        assert focus.active

addon_utils.disable('blender_toolbar', default_set=True)
with patch.object(native_icons, '_load_svg', side_effect=ValueError('Unreadable SVG')):
    addon_utils.enable('blender_toolbar', default_set=True)
    assert len(native_icons.errors()) == len(native_icons.SOURCES)
    assert native_icons.resource_counts()[:2] == (0, 0)
    addon_utils.disable('blender_toolbar', default_set=True)
assert native_icons.resource_counts() == (0, 0, 0, 0)
original = bpy.utils.register_class
calls = 0


def fail_registration(cls):
    global calls
    calls += 1
    if calls == 4:
        raise RuntimeError('Simulated registration failure')
    original(cls)


with patch.object(bpy.utils, 'register_class', side_effect=fail_registration):
    try:
        registration.register()
    except RuntimeError as error:
        assert 'Simulated' in str(error)
    else:
        raise AssertionError('The simulated registration failure was not raised')
assert registration._resources is None
assert native_icons.resource_counts() == (0, 0, 0, 0)
assert not any(cls.is_registered for cls in registration._CLASSES)
addon_utils.enable('blender_toolbar', default_set=True)

context = bpy.context
window = context.window
screen = window.screen
viewport = next(area for area in screen.areas if area.type == 'VIEW_3D')
with context.temp_override(area=viewport):
    assert bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5) == {'FINISHED'}
areas = sorted((area for area in screen.areas if area.type == 'VIEW_3D'), key=lambda area: area.x)
assert len(areas) == 2
camera_view, perspective_view = areas
camera_view.spaces.active.region_3d.view_perspective = 'CAMERA'
perspective_view.spaces.active.region_3d.view_perspective = 'PERSP'
host = next(area for area in screen.areas if area.type == 'DOPESHEET_EDITOR')
host.type = 'TEXT_EDITOR'
with context.temp_override(area=host):
    assert bpy.ops.blender_toolbar.toggle_host() == {'FINISHED'}
    assert is_toolbar(host.spaces.active)
    target, error = viewports.resolve_viewport(context)
    assert error is None and target[0] == perspective_view
    assert not viewports._targets
region = next(region for region in perspective_view.regions if region.type == 'WINDOW')
with context.temp_override(area=perspective_view, region=region):
    assert viewports.BLENDERTOOLBAR_OT_remember_viewport.invoke(None, context, None) == {'PASS_THROUGH'}
with context.temp_override(area=host):
    target, error = viewports.resolve_viewport(context)
    assert error is None and target[0] == perspective_view
# A stale target falls back to the non-camera viewport.
viewports._targets[window.as_pointer()] = (screen.as_pointer(), 0)
with context.temp_override(area=host):
    assert viewports.resolve_viewport(context)[0][0] == perspective_view
with context.temp_override(area=perspective_view, region=region):
    viewports.remember_viewport(context)

for obj in context.selected_objects:
    obj.select_set(False)
selected = []
for name in ('ToolbarSelectedA', 'ToolbarSelectedB', 'ToolbarUnselected'):
    obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    context.collection.objects.link(obj)
    if name != 'ToolbarUnselected':
        obj.select_set(True)
        selected.append(obj)
context.view_layer.objects.active = selected[0]
untouched = bpy.data.objects['ToolbarUnselected']
selected[1].rotation_mode = 'QUATERNION'
selected[1].lock_rotations_4d = True
for obj in (*selected, untouched):
    obj.lock_location = (True, False, True)
    obj.lock_rotation = (False, True, False)
    obj.lock_scale = (True, False, False)
    obj.lock_rotation_w = True
untouched_locks = (tuple(untouched.lock_location), tuple(untouched.lock_rotation),
                   tuple(untouched.lock_scale), untouched.lock_rotation_w)
with context.temp_override(area=host):
    assert run_action(context, camera_view.x + 1, 'LOCK_TRANSLATION') is None
    for obj in selected:
        assert all(obj.lock_location) and all(obj.lock_rotation) and all(obj.lock_scale)
        assert obj.lock_rotation_w
    assert run_action(context, camera_view.x + 1, 'UNLOCK_TRANSLATION') is None
    for obj in selected:
        assert not any((*obj.lock_location, *obj.lock_rotation, *obj.lock_scale, obj.lock_rotation_w))
    assert selected[1].lock_rotations_4d and selected[1].rotation_mode == 'QUATERNION'
    assert (tuple(untouched.lock_location), tuple(untouched.lock_rotation),
            tuple(untouched.lock_scale), untouched.lock_rotation_w) == untouched_locks
with context.temp_override(area=perspective_view, region=region):
    assert bpy.ops.blender_toolbar.rename_selected(base_name='ToolbarRenamed') == {'FINISHED'}
    assert {obj.name for obj in selected} == {'ToolbarRenamed_001', 'ToolbarRenamed_002'}
    assert untouched.name == 'ToolbarUnselected'
    previous = {obj.name for obj in selected}
    assert bpy.ops.blender_toolbar.rename_selected(base_name='   ') == {'CANCELLED'}
    assert previous == {obj.name for obj in selected}

for obj in context.selected_objects:
    obj.select_set(False)
for name in ('ToolbarCurveSelected', 'ToolbarCurveUntouched'):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    points = curve.splines.new('POLY').points
    points.add(1)
    points[0].co, points[1].co = (0, 0, 0, 1), (1, 0, 0, 1)
    obj = bpy.data.objects.new(name, curve)
    context.collection.objects.link(obj)
    if name == 'ToolbarCurveSelected':
        obj.select_set(True)
        context.view_layer.objects.active = obj
with context.temp_override(area=host):
    assert run_action(context, camera_view.x + 1, 'CONVERT_MESH') is None
assert bpy.data.objects['ToolbarCurveSelected'].type == 'MESH'
assert bpy.data.objects['ToolbarCurveUntouched'].type == 'CURVE'
with context.temp_override(area=host):
    assert run_action(context, 0, 'CONVERT_MESH') is None  # Selected mesh is also supported.
with context.temp_override(area=perspective_view, region=region):
    bpy.ops.object.mode_set(mode='EDIT')
with context.temp_override(area=host):
    assert 'Object Mode' in run_action(context, 0, 'CONVERT_MESH')
    assert 'Object Mode' in run_action(context, 0, 'LOCK_TRANSLATION')
with context.temp_override(area=perspective_view, region=region):
    bpy.ops.object.mode_set(mode='OBJECT')
for entry in ACTIONS.values():
    if entry.operator and not entry.provider:
        assert resolve_operator(entry)[1] is None, entry

output = ROOT / 'dist/runtime-0.1.31.blend'
output.parent.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(output))
bpy.ops.wm.open_mainfile(filepath=str(output))
assert not viewports._targets
assert any(is_toolbar(area.spaces.active) for area in bpy.context.screen.areas)
print('RUNTIME_31_PASSED', bpy.app.version_string, 'lifecycle, partial cleanup, targeting, selection commands, conversion, modes, restoration')
