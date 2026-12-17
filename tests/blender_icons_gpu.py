"""Run in interactive Blender with --factory-startup --python tests/blender_icons_gpu.py.

Verifies all native assets at three sizes on dark/light foregrounds in two
windows, then repeats after disable/enable. Writes an ignored JSON result and exits.
"""

import json
from pathlib import Path
import sys
from time import monotonic

import bpy
import addon_utils

bpy.context.preferences.use_preferences_save = False
import gpu
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
module = addon_utils.enable('blender_toolbar', default_set=True)
module.preferences.buttons.get_preferences(bpy.context).auto_setup_workspace = False
from blender_toolbar.icons import native

assert not native.errors(), native.errors()
host = next(area for area in bpy.context.screen.areas if area.type == 'DOPESHEET_EDITOR')
host.type = 'TEXT_EDITOR'
with bpy.context.temp_override(area=host):
    assert bpy.ops.blender_toolbar.toggle_host() == {'FINISHED'}

_phase = 0
_seen = [set(), set()]
_failure = None
_started = monotonic()


def verify_draw():
    """Exercise GPU resources in the actual window's drawing context."""
    global _failure
    window_id = bpy.context.window.as_pointer()
    if _failure or window_id in _seen[_phase]:
        return
    previous_viewport = gpu.state.viewport_get()
    offscreen = None
    try:
        keys = tuple(native.SOURCES)
        width, height = len(keys) * 64, 6 * 64
        offscreen = gpu.types.GPUOffScreen(width, height)
        with offscreen.bind(), gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.state.viewport_set(0, 0, width, height)
            gpu.matrix.load_matrix(Matrix.Identity(4))
            gpu.matrix.load_projection_matrix(Matrix(((2/width, 0, 0, -1), (0, 2/height, 0, -1),
                                                       (0, 0, -1, 0), (0, 0, 0, 1))))
            framebuffer = gpu.state.active_framebuffer_get()
            framebuffer.clear(color=(0, 0, 0, 0))
            for row in range(6):
                size = (16, 28, 48)[row % 3]
                foreground = (0.95, 0.95, 0.95, 1) if row < 3 else (0.08, 0.08, 0.08, 1)
                for column, key in enumerate(keys):
                    assert native.draw(key, column * 64 + (64-size)/2, row * 64 + 32,
                                       size, foreground), key
            assert not native.errors(), native.errors()
            pixels = framebuffer.read_color(0, 0, width, height, 4, 0, 'UBYTE')
            for row in range(6):
                for column, key in enumerate(keys):
                    assert any(pixels[y][x][3] > 0
                               for y in range(row*64, (row+1)*64)
                               for x in range(column*64, (column+1)*64)), (key, row)
                    if key == 'EXTRUDE' and row == 2:
                        assert any(pixels[y][x][0] > 140 and pixels[y][x][1] > 140
                                   and abs(pixels[y][x][0] - pixels[y][x][1]) < 20
                                   and pixels[y][x][3] > 30
                                   for y in range(row*64, (row+1)*64)
                                   for x in range(column*64, (column+1)*64)), 'Extrude neutral edges disappeared'
                    if key == 'RENDERVIEW' and row == 2:
                        assert any(pixels[y][x][1] > pixels[y][x][0] + 40
                                   and pixels[y][x][2] > pixels[y][x][0] + 40
                                   and pixels[y][x][3] > 100
                                   for y in range(row*64, (row+1)*64)
                                   for x in range(column*64, (column+1)*64)), 'RenderView opening arrow lost its cyan accent'
        _seen[_phase].add(window_id)
    except Exception as error:
        _failure = repr(error)
    finally:
        gpu.state.viewport_set(*previous_viewport)
        if offscreen is not None:
            offscreen.free()


_handle = bpy.types.SpaceTextEditor.draw_handler_add(verify_draw, (), 'WINDOW', 'POST_PIXEL')


def finish(passed):
    """Write observable results, remove the test callback, and quit this disposable process."""
    bpy.types.SpaceTextEditor.draw_handler_remove(_handle, 'WINDOW')
    output = ROOT / 'dist/native-icon-gpu-verification.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({'passed': passed, 'blender': bpy.app.version_string,
                                  'version': list(module.bl_info['version']),
                                  'windows_per_phase': [len(seen) for seen in _seen],
                                  'assets': len(native.SOURCES), 'sizes': [16, 28, 48],
                                  'dark_and_light': True, 'failure': _failure,
                                  'resources': native.resource_counts()}, indent=2), encoding='utf-8')
    bpy.ops.wm.quit_blender()


def advance():
    """Manage isolated test windows and lifecycle, outside the drawing callback."""
    global _phase, _failure
    if _failure or monotonic() - _started > 45:
        if not _failure:
            _failure = 'Timed out waiting for both windows to draw'
        finish(False)
        return None
    if len(_seen[0]) == 1 and len(bpy.context.window_manager.windows) == 1:
        previous = {window.as_pointer() for window in bpy.context.window_manager.windows}
        bpy.ops.wm.window_new()
        new_window = next(window for window in bpy.context.window_manager.windows
                          if window.as_pointer() not in previous)
        new_host = new_window.screen.areas[0]
        new_host.type = 'TEXT_EDITOR'
        new_host.spaces.active.text = host.spaces.active.text
        new_host.tag_redraw()
    if len(_seen[_phase]) >= 2:
        if _phase == 0:
            addon_utils.disable('blender_toolbar', default_set=False)
            assert native.resource_counts() == (0, 0, 0, 0)
            addon_utils.enable('blender_toolbar', default_set=False)
            assert native.resource_counts()[:2] == (0, 61)
            _phase = 1
            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    area.tag_redraw()
        else:
            finish(True)
            return None
    return 0.5


bpy.app.timers.register(advance, first_interval=1)
