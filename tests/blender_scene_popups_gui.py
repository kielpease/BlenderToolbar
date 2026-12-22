"""Regression: scene windows open after file loading without a viewport click."""

from pathlib import Path
import importlib
import json
import sys
import traceback
import bpy
import addon_utils

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
bpy.context.preferences.use_preferences_save = False
addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.actions import floating, viewports
from blender_toolbar.actions.mesh_actions import run_action
from blender_toolbar.preferences.buttons import get_preferences
from blender_toolbar.ui import workspace

get_preferences(bpy.context).auto_setup_workspace = False
workspace.cancel_startup_setup()
PACKAGES = ('blender_material_browser', 'renderview_pro', 'blender_object_renamer')
sys.path.insert(0, str(ROOT / 'scripts'))
from dev_paths import checkout
for tool in ('material_browser', 'renderview', 'object_renamer'):
    sys.path.insert(0, str(checkout(tool)))
for name in PACKAGES:
    assert addon_utils.enable(name, default_set=False) is not None
hosts = [importlib.import_module(name + ('.render_settings' if name == 'renderview_pro' else '') + '._shared.floating') for name in PACKAGES]
window = bpy.context.window
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
with bpy.context.temp_override(area=area):
    bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5)
host = next(a for a in window.screen.areas if a.type == 'PROPERTIES')
host.type = 'TEXT_EDITOR'
with bpy.context.temp_override(area=host):
    bpy.ops.blender_toolbar.toggle_host()
with bpy.context.temp_override(area=area):
    viewports.remember_viewport(bpy.context)
assert viewports._targets
material = bpy.data.materials.new('Scene Popup Regression Material')
material.use_nodes = True
window.view_layer.objects.active.data.materials.append(material)
fixture = ROOT / 'dist/new-scene-popup30.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(fixture))
bpy.ops.wm.open_mainfile(filepath=str(fixture))
workspace.cancel_startup_setup()
assert not viewports._targets
window = bpy.context.window_manager.windows[0]
host = next(a for a in window.screen.areas if a.type == 'TEXT_EDITOR')
region = next(r for r in host.regions if r.type == 'WINDOW')
report = {'passed': False, 'blender': bpy.app.version_string,
          'actual_file_load_cleared_target': True, 'checks': []}
phase = 0


def open_scene_panels(render_available=True):
    for action in ('MATERIALS', 'RENDER_SETTINGS', 'RENAME_SELECTED'):
        with bpy.context.temp_override(window=window, area=host, region=region):
            error = run_action(bpy.context, 0, action)
            if action == 'RENDER_SETTINGS' and not render_available:
                assert error == 'Install and enable RenderView PRO', error
                # Public rendering requires the active provider; the bundled legacy
                # operator is checked explicitly as saved-layout compatibility.
                assert bpy.ops.blender_toolbar.render_controls('INVOKE_DEFAULT') == {'FINISHED'}
            else:
                assert error is None, (action, error)
    assert not viewports._targets


def add_objects_without_target():
    window.scene.cursor.location = (3, 4, 5)
    cube = None
    for action, kind in (('ADD_CUBE', 'MESH'), ('ADD_UV_SPHERE', 'MESH'),
                         ('ADD_CYLINDER', 'MESH'), ('ADD_PLANE_AT_CURSOR', 'MESH'),
                         ('ADD_CAMERA', 'CAMERA'), ('ADD_AREA_LIGHT', 'LIGHT'),
                         ('ADD_RECTANGLE_AT_CURSOR', 'CURVE')):
        before = len(window.scene.objects)
        with bpy.context.temp_override(window=window, area=host, region=region):
            error = run_action(bpy.context, 0, action, record_undo=True)
        assert error is None, (action, error)
        obj = window.view_layer.objects.active
        assert len(window.scene.objects) == before + 1
        assert obj.type == kind and tuple(obj.location) == (3, 4, 5), (action, obj.type, tuple(obj.location))
        assert not viewports._targets
        if action == 'ADD_CUBE':
            cube = obj
        if action == 'ADD_AREA_LIGHT':
            assert obj.data.type == 'AREA' and obj.data.shape == 'RECTANGLE'
        if action == 'ADD_RECTANGLE_AT_CURSOR':
            assert obj.data.splines[0].use_cyclic_u
    return cube


def tick():
    global phase
    try:
        if phase == 0:
            assert len([a for a in window.screen.areas if a.type == 'VIEW_3D']) == 2
            open_scene_panels()
        elif phase == 1:
            assert not hosts[0]._windows and all(len(h._windows) == 1 for h in hosts[1:])
            report['checks'].append('after actual file reload, all standalone scene panels open with multiple viewports and no remembered target')
            add_objects_without_target()
            report['checks'].append('all seven built-in Add commands create at the 3D cursor after file reload without a viewport click')
            before = len(window.scene.objects)
            with bpy.context.temp_override(window=window, area=host, region=region):
                assert run_action(bpy.context, 0, 'MOVE_TOOL') is None
            assert len(window.scene.objects) == before
            for name in PACKAGES:
                addon_utils.disable(name, default_set=False)
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.type = 'NODE_EDITOR'
            open_scene_panels(render_available=False)
        elif phase == 2:
            assert len(floating._windows) == 3
            assert not any(a.type == 'VIEW_3D' for a in window.screen.areas)
            cube = add_objects_without_target()
            report['checks'].append('all seven Add commands also work when the window has no 3D Viewport')
            with bpy.context.temp_override(window=window, area=host, region=region):
                for obj in bpy.context.selected_objects:
                    obj.select_set(False)
                cube.select_set(True)
                window.view_layer.objects.active = cube
                before_vertices = len(cube.data.vertices)
                before_objects = len(window.scene.objects)
                bpy.ops.object.mode_set(mode='EDIT')
                assert 'Object Mode' in run_action(bpy.context, 0, 'ADD_CAMERA')
                error = run_action(bpy.context, 0, 'ADD_PLANE_AT_CURSOR')
                assert error is None, error
                bpy.ops.object.mode_set(mode='OBJECT')
                assert len(cube.data.vertices) == before_vertices + 4
                assert len(window.scene.objects) == before_objects
            report['checks'].append('mesh additions retain Edit Mode behavior; camera creation retains its Object Mode guard')
            report['checks'].append('bundled fallback scene panels open even when this window has no 3D Viewport')
            from blender_toolbar.actions.materials import open_material_graph
            key, browser = next((key, entry) for key, entry in floating._windows.items()
                                if entry['operator'] == 'blender_toolbar.scene_materials')
            panel = next(w for w in bpy.context.window_manager.windows if w.as_pointer() == key)
            panel_area = panel.screen.areas[0]
            before_windows = {w.as_pointer() for w in bpy.context.window_manager.windows}
            with bpy.context.temp_override(window=panel, area=panel_area,
                    region=next(r for r in panel_area.regions if r.type == 'WINDOW')):
                material = bpy.data.materials['Scene Popup Regression Material']
                assert open_material_graph(bpy.context, str(material.as_pointer()), str(browser['origin_area'])) is None
            graph = next(w for w in bpy.context.window_manager.windows if w.as_pointer() not in before_windows)
            assert graph.screen.areas[0].spaces.active.node_tree == material.node_tree
            report['checks'].append('fallback material graph opens from a non-viewport source editor')
            # Full editor launchers must not consult the modeling target either.
            with bpy.context.temp_override(window=window, area=host, region=region):
                assert run_action(bpy.context, 0, 'FULL_RENDER_PROPERTIES') is None
                assert run_action(bpy.context, 0, 'MATERIAL_PROPERTIES') is None
                assert run_action(bpy.context, 0, 'VIEWPORT') is None
            assert not viewports._targets
            report['checks'].append('full Properties and new 3D Viewport windows open without setting a modeling target')
            floating.close_all()
            for area in window.screen.areas:
                if area.type == 'NODE_EDITOR':
                    area.type = 'VIEW_3D'
            viewport = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            with bpy.context.temp_override(window=window, area=viewport,
                    region=next(r for r in viewport.regions if r.type == 'WINDOW')):
                viewports.remember_viewport(bpy.context)
            before = len(window.scene.objects)
            with bpy.context.temp_override(window=window, area=host, region=region):
                assert run_action(bpy.context, 0, 'ADD_CUBE') is None
            assert len(window.scene.objects) == before + 1
            report['checks'].append('view-based tools fall back to the main viewport after scene reload')
            addon_utils.disable('blender_toolbar', default_set=True)
            for other in list(bpy.context.window_manager.windows):
                if other != window:
                    with bpy.context.temp_override(window=other, area=other.screen.areas[0]):
                        bpy.ops.wm.window_close()
            report['passed'] = True
            (ROOT / 'dist/new-scene-popup30.json').write_text(json.dumps(report, indent=2))
            print('NEW_SCENE_POPUPS_PASSED', report, flush=True)
            bpy.ops.wm.quit_blender()
            return None
        phase += 1
        return 2.5
    except Exception as error:
        traceback.print_exc()
        report['error'] = repr(error)
        (ROOT / 'dist/new-scene-popup30.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3)
