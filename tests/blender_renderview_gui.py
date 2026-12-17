"""Check optional RenderView launch, shared layout, and the approved icon."""

import argparse
import json
from pathlib import Path
import sys
import traceback

import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--renderview-root', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(ROOT))
bpy.context.preferences.use_preferences_save = False
assert addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.actions import viewports
from blender_toolbar.actions.mesh_actions import ACTIONS, action_error, resolve_operator, run_action
from blender_toolbar.icons import native
from blender_toolbar.preferences.buttons import get_preferences, import_layout, layout_snapshot
from blender_toolbar.ui import workspace

workspace.cancel_startup_setup()
source = bpy.context.window
report = {'passed': False, 'blender': bpy.app.version_string, 'checks': []}
phase = 0


def context():
    area = max(source.screen.areas, key=lambda a: a.width * a.height)
    return bpy.context.temp_override(window=source, area=area,
        region=next(r for r in area.regions if r.type == 'WINDOW'))


def tick():
    global phase
    try:
        with context():
            if phase == 0:
                entry = ACTIONS['OPEN_RENDERVIEW']
                operator, error = resolve_operator(entry)
                assert operator is None and 'Install and enable RenderView PRO' in error
                assert 'renderview_pro' not in sys.modules
                report['checks'].append('Absent add-on gives a clear availability message with no import or enable')
                preferences = get_preferences(bpy.context)
                import_layout(preferences, ROOT / 'config/blender_toolbar/layout.json')
                saved = layout_snapshot(preferences)
                viewer_actions = {'OPEN_RENDERVIEW'} | {
                    command['id'] for command in saved['commands']
                    if command['operator'] == 'renderview_pro.open'}
                viewer_buttons = [b for b in saved['buttons'] if b['action'] in viewer_actions]
                assert len(viewer_buttons) == 1
                actions = [b['action'] for b in saved['buttons']]
                assert actions.index(viewer_buttons[0]['action']) == actions.index('RENDER_SETTINGS') + 1
                assert native.icon_value('RENDERVIEW') > 0 and not native.errors(), native.errors()
                width, height, pixels = native._pixels['RENDERVIEW']
                assert any(pixels[i + 3] > .5 and pixels[i + 1] > pixels[i] + .1
                           and pixels[i + 2] > pixels[i] + .1 for i in range(0, len(pixels), 4))
                # Save the actual bundled SVG rasterization for visual inspection.
                image = bpy.data.images.new('RenderView icon preview', width=width, height=height, alpha=True)
                image.pixels.foreach_set(pixels)
                image.filepath_raw = str(ROOT / 'dist/renderview-icon-preview.png')
                image.file_format = 'PNG'
                image.save()
                bpy.data.images.remove(image)
                report['checks'].append('Shared layout places the frame-buffer action after Render Settings; SVG loads with cyan accent')
                sys.path.insert(0, str(args.renderview_root))
                assert addon_utils.enable('renderview_pro', default_set=True)
                for obj in source.view_layer.objects:
                    obj.select_set(False)
                source.view_layer.objects.active = None
                # Open from a non-viewport editor with no remembered modeling target.
                max(source.screen.areas, key=lambda a: a.width * a.height).type = 'TEXT_EDITOR'
                viewports.clear_targets()
            elif phase == 1:
                assert not viewports._targets
                assert action_error(bpy.context, ACTIONS['OPEN_RENDERVIEW']) is None
                report['source'] = (source.scene.as_pointer(), source.view_layer.as_pointer())
                report['before'] = [w.as_pointer() for w in bpy.context.window_manager.windows]
                assert run_action(bpy.context, 0, 'OPEN_RENDERVIEW') is None
            elif phase == 2:
                viewer = next(w for w in bpy.context.window_manager.windows if w.as_pointer() not in report['before'])
                assert viewer.parent is None and viewer.screen.is_temporary
                assert len(viewer.screen.areas) == 1 and viewer.screen.areas[0].type == 'IMAGE_EDITOR'
                assert (source.scene.as_pointer(), source.view_layer.as_pointer()) == tuple(report['source'])
                assert source.view_layer.objects.active is None
                assert not bpy.app.is_job_running('RENDER')
                before = {w.as_pointer() for w in bpy.context.window_manager.windows}
                assert run_action(bpy.context, 0, 'OPEN_RENDERVIEW') is None
                assert before == {w.as_pointer() for w in bpy.context.window_manager.windows}
                report['checks'].append('Actual RenderView PRO opens/reuses its Image Editor frame buffer without selection, viewport history, or starting a render')
                with bpy.context.temp_override(window=viewer, area=viewer.screen.areas[0]):
                    bpy.ops.wm.window_close()
            elif phase == 3:
                addon_utils.disable('renderview_pro', default_set=True)
                assert 'Install and enable RenderView PRO' in resolve_operator(ACTIONS['OPEN_RENDERVIEW'])[1]
                addon_utils.disable('blender_toolbar', default_set=True)
                assert native.resource_counts() == (0, 0, 0, 0)
                report['passed'] = True
                report.pop('source')
                report.pop('before')
                finish()
                return None
        phase += 1
        return 1
    except Exception:
        report['error'] = traceback.format_exc()
        print(report['error'], flush=True)
        finish()
        return None


def finish():
    (ROOT / 'dist/renderview-integration.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('RENDERVIEW_INTEGRATION_RESULT', json.dumps(report), flush=True)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=2)
