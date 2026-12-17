"""Disposable GUI checks for independent panel windows and source dispatch."""

from pathlib import Path
import json
import sys
import traceback
from time import monotonic
import bpy
import addon_utils

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
bpy.context.preferences.use_preferences_save = False
addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.actions import floating, viewports
from blender_toolbar.actions.mesh_actions import run_action, run_in_viewport
from blender_toolbar.ui import text_host
from blender_toolbar.ui import workspace
workspace.cancel_startup_setup()

source = bpy.context.window
viewport = next(a for a in source.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in viewport.regions if r.type == 'WINDOW')
report = {'passed': False, 'blender': bpy.app.version_string, 'checks': []}
phase = 0
started = monotonic()


def panel_context(window):
    area = window.screen.areas[0]
    return bpy.context.temp_override(window=window, area=area,
        region=next(r for r in area.regions if r.type == 'WINDOW'))


def tick():
    global phase
    try:
        assert monotonic() - started < 90, (phase, floating._windows)
        with bpy.context.temp_override(window=source, area=viewport, region=region):
            if phase == 0:
                viewports.remember_viewport(bpy.context)
                for action in ('RENDER_SETTINGS', 'MATERIALS', 'ADD_CAMERA'):
                    with bpy.context.temp_override(window=source, area=viewport, region=region):
                        error = run_action(bpy.context, 0, action, popup=action == 'ADD_CAMERA')
                        assert error is None, error
            elif phase == 1:
                assert len(floating._windows) == 3
                panels = [w for w in bpy.context.window_manager.windows if w != source]
                assert len(panels) == 3
                for panel in panels:
                    entry = floating._windows[panel.as_pointer()]
                    assert panel.screen.show_fullscreen
                    if entry.get('native_handle'):
                        from blender_toolbar.actions import native_windows
                        assert native_windows.window_title(entry['native_handle']) == entry['title']
                    assert all(r.width <= 1 and r.height <= 1 for r in panel.screen.areas[0].regions if r.type in {'HEADER', 'FOOTER', 'UI'})
                    assert entry['confirm_text'] == ''
                    assert entry.get('fitted_size'), entry
                    width, height = entry['fitted_size']
                    assert abs(panel.width - width) < 5 and abs(panel.height - height) < 5, (entry['operator'], panel.width, panel.height, width, height)
                report['checks'].append('live panels have no Close/Cancel footer; compact frame dimensions verified')
                scene = source.scene
                scene.cursor.location = (3, 4, 5)
                command = next(w for w in panels if floating._windows[w.as_pointer()]['operator'].endswith('action_popup'))
                with panel_context(command):
                    for action, kind in [('ADD_CAMERA', 'CAMERA'), ('ADD_AREA_LIGHT', 'LIGHT'), ('ADD_RECTANGLE_AT_CURSOR', 'CURVE')]:
                        assert run_in_viewport(bpy.context, str(viewport.as_pointer()), action) is None
                        obj = source.view_layer.objects.active
                        assert obj.type == kind and tuple(obj.location) == (3, 4, 5)
                        assert list(source.view_layer.objects.selected) == [obj]
                        if kind == 'LIGHT':
                            assert obj.data.type == 'AREA' and obj.data.shape == 'RECTANGLE'
                            assert obj.data.size == 2 and obj.data.size_y == 1
                        if kind == 'CURVE':
                            spline = obj.data.splines[0]
                            assert obj.data.dimensions == '2D' and obj.data.fill_mode == 'NONE'
                            assert spline.use_cyclic_u and len(spline.points) == 4
                            assert [tuple(p.co) for p in spline.points] == [(-1, -.5, 0, 1), (1, -.5, 0, 1), (1, .5, 0, 1), (-1, .5, 0, 1)]
                    original_scene = source.scene
                    source.scene = bpy.data.scenes.new('Changed source')
                    assert 'source window' in run_in_viewport(bpy.context, str(viewport.as_pointer()), 'ADD_CAMERA')
                    source.scene = original_scene
                report['checks'].append('three independent windows; camera/light/closed curve in original viewport at cursor; stale scene rejected')
                # Native window closure, equivalent to the OS title-bar X.
                with panel_context(command):
                    bpy.ops.wm.window_close()
            elif phase == 2:
                assert len(floating._windows) == 2
                assert len(bpy.context.window_manager.windows) == 3
                report['checks'].append('closing one native window preserves source and other panels')
                panel = next(w for w in bpy.context.window_manager.windows if w != source)
                panel.event_simulate(type='ESC', value='PRESS')
                panel.event_simulate(type='ESC', value='RELEASE')
            elif phase == 3:
                assert len(floating._windows) == 1
                report['checks'].append('dialog cancellation closes its owned window')
                addon_utils.disable('blender_toolbar', default_set=True)
                assert len(bpy.context.window_manager.windows) == 1
                assert not floating._windows and not floating._canvases
                assert not bpy.app.timers.is_registered(floating._maintain)
                assert not any(t.get(floating.CANVAS_MARKER) for t in bpy.data.texts), [(t.name, t.users, t.use_fake_user) for t in bpy.data.texts if t.get(floating.CANVAS_MARKER)]
                report['checks'].append('disable closes owned panels and removes canvases/timer only')
                addon_utils.enable('blender_toolbar', default_set=True)
                workspace.cancel_startup_setup()
                assert run_action(bpy.context, 0, 'RENDER_SETTINGS') is None
            elif phase == 4:
                assert len(floating._windows) == 1
                assert run_action(bpy.context, 0, 'RENAME_SELECTED') is None
            elif phase == 5:
                assert len(floating._windows) == 2, [entry['operator'] for entry in floating._windows.values()]
                rename = next(w for w in bpy.context.window_manager.windows if floating._windows.get(w.as_pointer(), {}).get('operator') == 'blender_toolbar.rename_selected')
                with panel_context(rename):
                    floating._windows[rename.as_pointer()]['owner'].base_name = 'Floating Rectangle'
                    assert bpy.ops.blender_toolbar.apply_panel() == {'FINISHED'}
                assert source.view_layer.objects.active.name == 'Floating Rectangle'
                report['checks'].append('Rename opens independently and applies to source selection')
            elif phase == 6:
                assert len(floating._windows) == 1
                # Exercise load handlers without replacing the disposable test file.
                floating.on_load()
                floating.after_load()
            elif phase == 7:
                assert not floating._windows and not floating._canvases
                report['checks'].append('load cleanup closes panels with invalidated context')
                assert run_action(bpy.context, 0, 'RENDER_SETTINGS') is None
                assert any('pending_invoke' in e for e in floating._windows.values())
                addon_utils.disable('blender_toolbar', default_set=True)
                assert len(bpy.context.window_manager.windows) == 1
                assert not floating._windows and not bpy.app.timers.is_registered(floating._maintain)
                report['checks'].append('disable while resize/invoke is pending leaves no owned windows or timer')
                addon_utils.enable('blender_toolbar', default_set=True)
                workspace.cancel_startup_setup()
                from blender_toolbar.preferences import buttons
                buttons._layout_path = lambda: ROOT / 'dist/panel-test-layout27.json'
                host = next(a for a in source.screen.areas if a.type == 'PROPERTIES')
                host.type = 'TEXT_EDITOR'
                with bpy.context.temp_override(window=source, area=host,
                        region=next(r for r in host.regions if r.type == 'WINDOW')):
                    bpy.ops.blender_toolbar.toggle_host()
                    assert bpy.ops.blender_toolbar.setup('INVOKE_DEFAULT') == {'FINISHED'}
            elif phase == 8:
                panel = next(w for w in bpy.context.window_manager.windows if w != source)
                if 'pending_invoke' in floating._windows[panel.as_pointer()]:
                    return 0.2
                assert floating._windows[panel.as_pointer()]['confirm_text'] == 'Save Toolbar'
                with panel_context(panel):
                    assert bpy.ops.blender_toolbar.apply_panel() == {'FINISHED'}
                saved = json.loads((ROOT / 'dist/panel-test-layout27.json').read_text())
                assert saved['version'] == 4 and saved['buttons']
                report['checks'].append('Setup has one Save Toolbar action; Apply dispatcher writes isolated layout JSON')
            elif phase == 9:
                assert not floating._windows
                addon_utils.disable('blender_toolbar', default_set=True)
                report['passed'] = True
                (ROOT / 'dist/floating27-gui-verification.json').write_text(json.dumps(report, indent=2))
                print('FLOATING_GUI_PASSED', report, flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 2
    except Exception as error:
        traceback.print_exc()
        report['error'] = repr(error)
        (ROOT / 'dist/floating27-gui-verification.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3)
