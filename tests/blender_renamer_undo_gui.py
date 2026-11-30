"""Verify one-step Undo/Redo of the independent Renamer's native Apply action."""

from pathlib import Path
from zipfile import ZipFile
import importlib
import json
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
destination = ROOT / 'dist/renamer-undo'
with ZipFile(ROOT / 'dist/tools/blender_object_renamer-0.1.11.zip') as archive:
    assert all(name.startswith('blender_object_renamer/') and '..' not in Path(name).parts for name in archive.namelist())
    archive.extractall(destination)
sys.path.insert(0, str(destination))
module = importlib.import_module('blender_object_renamer')
module.register()
host = importlib.import_module('blender_object_renamer._shared.floating')
window = bpy.context.window
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
original_name = window.view_layer.objects.active.name
phase = 0


def tick():
    global phase
    try:
        with bpy.context.temp_override(window=window, area=area, region=region):
            if phase == 0:
                bpy.ops.ed.undo_push(message='Before standalone rename')
                assert bpy.ops.blender_object_renamer.open('INVOKE_DEFAULT') == {'FINISHED'}
            elif phase == 1:
                panel = next(w for w in bpy.context.window_manager.windows if w.as_pointer() in host._windows)
                panel_area = panel.screen.areas[0]
                with bpy.context.temp_override(window=panel, area=panel_area,
                        region=next(r for r in panel_area.regions if r.type == 'WINDOW')):
                    host._windows[panel.as_pointer()]['owner'].base_name = 'Undoable Independent Rename'
                    assert bpy.ops.blender_object_renamer.apply_panel() == {'FINISHED'}
                assert window.view_layer.objects.active.name == 'Undoable Independent Rename'
            elif phase == 2:
                assert not host._windows
                assert bpy.ops.ed.undo() == {'FINISHED'}
                assert window.view_layer.objects.active.name == original_name
                assert bpy.ops.ed.redo() == {'FINISHED'}
                assert window.view_layer.objects.active.name == 'Undoable Independent Rename'
            elif phase == 3:
                assert not host._canvases
                module.unregister()
                assert not any(text.get(host.CANVAS_MARKER) for text in bpy.data.texts)
                report = {'passed': True, 'blender': bpy.app.version_string, 'one_step_undo_redo': True}
                (ROOT / 'dist/standalone-renamer-undo.json').write_text(json.dumps(report, indent=2))
                print('STANDALONE_RENAMER_UNDO_PASSED', report, flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 2
    except Exception as error:
        traceback.print_exc()
        (ROOT / 'dist/standalone-renamer-undo.json').write_text(json.dumps({'passed': False, 'error': repr(error)}))
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3)
