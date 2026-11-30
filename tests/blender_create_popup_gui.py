"""Creation launchers and their Run buttons must not require viewport history."""

from pathlib import Path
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
from blender_toolbar.ui import workspace
workspace.cancel_startup_setup()
window = bpy.context.window
viewport = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
with bpy.context.temp_override(area=viewport):
    bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5)
host = next(a for a in window.screen.areas if a.type == 'PROPERTIES')
host.type = 'TEXT_EDITOR'
with bpy.context.temp_override(area=host):
    bpy.ops.blender_toolbar.toggle_host()
region = next(r for r in host.regions if r.type == 'WINDOW')
window.scene.cursor.location = (3, 4, 5)
before = len(window.scene.objects)
phase = 0


def tick():
    global phase
    try:
        if phase == 0:
            with bpy.context.temp_override(window=window, area=host, region=region):
                assert run_action(bpy.context, 0, 'ADD_CAMERA', popup=True) is None
            assert len(window.scene.objects) == before
        elif phase == 1:
            panel = next(w for w in bpy.context.window_manager.windows if w.as_pointer() in floating._windows)
            entry = floating._windows[panel.as_pointer()]
            assert entry['operator'] == 'blender_toolbar.action_popup'
            area = panel.screen.areas[0]
            with bpy.context.temp_override(window=panel, area=area,
                    region=next(r for r in area.regions if r.type == 'WINDOW')):
                assert bpy.ops.blender_toolbar.run_popup_action(action='ADD_CAMERA',
                    viewport_id=entry['owner'].viewport_id) == {'FINISHED'}
            assert len(window.scene.objects) == before + 1
            assert window.view_layer.objects.active.type == 'CAMERA'
            assert tuple(window.view_layer.objects.active.location) == (3, 4, 5)
            assert not viewports._targets
            addon_utils.disable('blender_toolbar', default_set=True)
            report = {'passed': True, 'blender': bpy.app.version_string, 'creation_popup_without_target': True}
            (ROOT / 'dist/create-popup30.json').write_text(json.dumps(report, indent=2))
            print('CREATE_POPUP_PASSED', report, flush=True)
            bpy.ops.wm.quit_blender()
            return None
        phase += 1
        return 2
    except Exception as error:
        traceback.print_exc()
        (ROOT / 'dist/create-popup30.json').write_text(json.dumps({'passed': False, 'error': repr(error)}))
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3)
