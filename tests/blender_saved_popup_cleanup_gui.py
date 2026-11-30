"""Enable the tool after a file has already restored its saved popup screen."""

from pathlib import Path
import importlib
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'projects/BlenderRenderControls'))
bpy.context.preferences.use_preferences_save = False
module = importlib.import_module('blender_render_controls')
module.register()
host = importlib.import_module('blender_render_controls._shared.floating')


def check():
    try:
        assert len(bpy.context.window_manager.windows) == 1
        assert not bpy.context.window_manager.windows[0].screen.show_fullscreen
        assert not host._windows and not host._canvases
        assert not any(text.get(host.CANVAS_MARKER) for text in bpy.data.texts)
        module.unregister()
        print('SAVED_POPUP_CLEANUP_PASSED', bpy.app.version_string, flush=True)
    except Exception:
        traceback.print_exc()
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(check, first_interval=3)
