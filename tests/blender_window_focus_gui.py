"""Assert panel preservation through focus invocation; optionally simulate Space."""

import argparse
import ctypes
import importlib
import json
from pathlib import Path
import sys
from time import monotonic
import traceback

import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--companions', action='store_true')
parser.add_argument('--direct', action='store_true', help='Diagnose focus independently of key dispatch')
parser.add_argument('--simulate-space', action='store_true', help='Also test actual keymap dispatch')
parser.add_argument('--renderview-root', type=Path)
parser.add_argument('--development-root', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from dev_paths import checkout
bpy.context.preferences.use_preferences_save = False
assert addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.actions import floating, native_windows, viewport_focus
from blender_toolbar.ui import workspace
from blender_toolbar.preferences.buttons import get_preferences

workspace.cancel_startup_setup()
get_preferences(bpy.context).auto_setup_workspace = False
main = bpy.context.window
original = main.workspace
ordinary_workspaces = {w.as_pointer() for w in bpy.data.workspaces}
original_scenes = (main.scene.as_pointer(), main.view_layer.as_pointer())
report = {'passed': False, 'blender': bpy.app.version_string,
          'build': bpy.app.build_hash.decode(), 'checks': [], 'companions': args.companions}
report_path = ROOT / 'dist' / ('window-focus-companions.json' if args.companions else 'window-focus-toolbar.json')
hosts = [floating]
main_handles = native_windows.process_windows()
main_handle = next((h for h in main_handles if ' - Blender ' in (native_windows.window_title(h) or '')), 0)
if args.companions:
    for project, package in (('BlenderObjectRenamer', 'blender_object_renamer'),
                             ('BlenderMaterialBrowser', 'blender_material_browser'),
                             ('RenderViewPRO', 'renderview_pro')):
        tool = {'BlenderObjectRenamer': 'object_renamer', 'BlenderMaterialBrowser': 'material_browser', 'RenderViewPRO': 'renderview'}[project]
        path = args.renderview_root if tool == 'renderview' and args.renderview_root else checkout(tool, args.development_root)
        sys.path.insert(0, str(path))
        assert addon_utils.enable(package, default_set=True)
        hosts.append(importlib.import_module(package + ('.render_settings' if package == 'renderview_pro' else '') + '._shared.floating'))
if args.companions and not args.renderview_root:
    args.renderview_root = checkout('renderview', args.development_root)
if args.renderview_root and not args.companions:
    sys.path.insert(0, str(args.renderview_root))
    assert addon_utils.enable('renderview_pro', default_set=True)


def override(window, area=None):
    area = area or window.screen.areas[0]
    return bpy.context.temp_override(window=window, area=area,
        region=next(r for r in area.regions if r.type == 'WINDOW'))


def wait_for(predicate, label, timeout=12):
    deadline = monotonic() + timeout
    while not predicate():
        assert monotonic() < deadline, (label, viewport_focus.status(), report)
        yield


def settled():
    return all(not any('pending_invoke' in e for e in host._windows.values()) for host in hosts)


def source_view():
    return max((a for a in main.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)


def space():
    if not args.simulate_space:
        with override(main, source_view()):
            if args.direct:
                viewport_focus.toggle(bpy.context)
            else:
                assert bpy.ops.blender_toolbar.viewport_focus('INVOKE_DEFAULT') == {'FINISHED'}
        yield
        return
    area = source_view()
    region = next(r for r in area.regions if r.type == 'WINDOW')
    x, y = region.x + region.width // 2, region.y + region.height // 2
    if main_handle:
        api = native_windows._api()
        from ctypes import wintypes
        api.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
        api.SetForegroundWindow.argtypes = (wintypes.HWND,)
        api.ShowWindow(main_handle, 5)
        api.SetForegroundWindow(main_handle)
        yield
    main.cursor_warp(x, y)
    yield
    main.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    # Let Blender update its active editor before dispatching the keyboard event.
    yield
    main.event_simulate(type='SPACE', value='PRESS', x=x, y=y)
    main.event_simulate(type='SPACE', value='RELEASE', x=x, y=y)
    print('SPACE_SENT', viewport_focus._shortcut.type, viewport_focus._shortcut.active,
          main.screen.name, (x, y), flush=True)
    yield


def snapshot(windows):
    return {w.as_pointer(): (w.screen.as_pointer(), tuple((a.as_pointer(), a.type) for a in w.screen.areas))
            for w in windows}


def check(snapshot_before):
    live = {w.as_pointer(): w for w in bpy.context.window_manager.windows}
    assert set(snapshot_before) <= live.keys(), 'An existing OS window was closed'
    for pointer, state in snapshot_before.items():
        assert snapshot([live[pointer]])[pointer] == state, ('Panel editor was replaced', state, snapshot([live[pointer]]))
    assert (main.scene.as_pointer(), main.view_layer.as_pointer()) == original_scenes
    for host in hosts:
        for pointer in host._windows:
            with override(live[pointer]):
                with host.invocation_context(bpy.context) as source:
                    assert source.window == main
                    assert (source.scene.as_pointer(), source.view_layer.as_pointer()) == original_scenes


def z_order_above(child, parent):
    api = native_windows._api()
    from ctypes import wintypes
    api.GetWindow.argtypes = (wintypes.HWND, wintypes.UINT)
    api.GetWindow.restype = wintypes.HWND
    handle = child
    while handle:
        if handle == parent:
            return False
        handle = api.GetWindow(handle, 3)  # GW_HWNDPREV
    return True


def open_panels():
    host_area = next(a for a in main.screen.areas if a.type == 'TEXT_EDITOR')
    with override(main, host_area):
        assert bpy.ops.blender_toolbar.setup('INVOKE_DEFAULT') == {'FINISHED'}
    yield from wait_for(settled, 'Setup did not open')
    prefs_window = next(w for w in bpy.context.window_manager.windows
        if floating._windows.get(w.as_pointer(), {}).get('operator') == 'blender_toolbar.setup')
    with override(prefs_window):
        assert bpy.ops.blender_toolbar.custom_command('INVOKE_DEFAULT') == {'FINISHED'}
    yield from wait_for(settled, 'Custom Action did not open')
    custom = next(e for e in floating._windows.values() if e['operator'] == 'blender_toolbar.custom_command')
    parent = floating._windows[prefs_window.as_pointer()]
    if sys.platform == 'win32':
        assert custom['native_handle'] and parent['native_handle']
        assert z_order_above(custom['native_handle'], parent['native_handle']), 'Custom Action is behind Setup'
    with override(prefs_window):
        assert bpy.ops.blender_toolbar.custom_menu_editor('INVOKE_DEFAULT') == {'FINISHED'}
    yield from wait_for(settled, 'Menu Designer did not open')
    menu = next(e for e in floating._windows.values() if e['operator'] == 'blender_toolbar.custom_menu_editor')
    if sys.platform == 'win32':
        assert z_order_above(menu['native_handle'], parent['native_handle']), 'Menu Designer is behind Setup'
    with override(main, source_view()):
        if args.companions:
            for name in ('blender_object_renamer', 'blender_material_browser', 'renderview_pro'):
                operator = getattr(getattr(bpy.ops, name), 'open_render_settings' if name == 'renderview_pro' else 'open')
                assert 'FINISHED' in operator('INVOKE_DEFAULT')
        else:
            for name in ('rename_selected', 'scene_materials', 'render_controls'):
                assert 'FINISHED' in getattr(bpy.ops.blender_toolbar, name)('INVOKE_DEFAULT')
    yield from wait_for(settled, 'Tool panels did not open')
    # Give window sizing, graph framing and redraw timers time to complete.
    for _ in range(8):
        yield
    assert len(bpy.context.window_manager.windows) == 8


def close_panels():
    viewers = snapshot([w for w in bpy.context.window_manager.windows
                        if len(w.screen.areas) == 1 and w.screen.areas[0].type == 'IMAGE_EDITOR'])
    for host in hosts:
        host.close_all()
    check(viewers)
    # Scene Materials has its own graph host, separate from its dialog host.
    for window in list(bpy.context.window_manager.windows):
        if window != main:
            with override(window):
                bpy.ops.wm.window_close()
    yield from wait_for(lambda: len(bpy.context.window_manager.windows) == 1, 'Panel windows did not close')


def scenario():
    global main_handle, main_handles
    # A brand-new disposable profile can show Blender's startup splash, whose
    # UI handler consumes keyboard shortcuts before editor keymaps see them.
    for _ in range(2):
        main.event_simulate(type='ESC', value='PRESS')
        main.event_simulate(type='ESC', value='RELEASE')
        yield
    # Keep a toolbar and two viewports, as in the user's workspace.
    # Reuse the adjacent timeline so no split/move modal handler can consume
    # the shortcut events intended for the regression.
    next(a for a in main.screen.areas if a.type == 'DOPESHEET_EDITOR').type = 'VIEW_3D'
    host_area = next(a for a in main.screen.areas if a.type == 'PROPERTIES')
    host_area.type = 'TEXT_EDITOR'
    with override(main, host_area):
        bpy.ops.blender_toolbar.toggle_host()
    # Use a non-default layer to catch silent source view-layer substitution.
    main.view_layer = main.scene.view_layers.new('Window Test Source Layer')
    global original_scenes
    original_scenes = (main.scene.as_pointer(), main.view_layer.as_pointer())
    for _ in range(4):
        yield
    main_handles = native_windows.process_windows()
    main_handle = next((h for h in main_handles if ' - Blender ' in (native_windows.window_title(h) or '')), 0)
    for inside in (False, True):
        if inside:
            yield from space()
            yield from wait_for(lambda: bool(main.workspace.get(viewport_focus.MARKER))
                                and not viewport_focus.transition_pending(main), 'Focus shortcut did not expand')
        with override(main, source_view()):
            before = {w.as_pointer() for w in bpy.context.window_manager.windows}
            if args.renderview_root:
                assert 'FINISHED' in bpy.ops.renderview_pro.open('INVOKE_DEFAULT')
            else:
                view = bpy.context.preferences.view
                previous = view.render_display_type
                try:
                    view.render_display_type = 'WINDOW'
                    assert 'FINISHED' in bpy.ops.render.view_show('INVOKE_DEFAULT')
                finally:
                    view.render_display_type = previous
        viewer = next(w for w in bpy.context.window_manager.windows if w.as_pointer() not in before)
        assert viewer.parent is None and viewer.screen.is_temporary
        yield from open_panels()
        panels = [w for w in bpy.context.window_manager.windows if w != main]
        assert all(w.parent is None for w in panels), 'A panel still follows the parent workspace'
        state = snapshot(panels)
        if not inside:
            yield from space()
            yield from wait_for(lambda: bool(main.workspace.get(viewport_focus.MARKER))
                                and not viewport_focus.transition_pending(main), 'Space did not expand')
            check(state)
        yield from space()
        yield from wait_for(lambda: main.workspace == original, 'Space did not restore')
        for _ in range(4):
            yield
        check(state)
        report['checks'].append(('Opened inside focus' if inside else 'Opened before focus')
                                + (': actual Space shortcut' if args.simulate_space else
                                   ': direct toggle' if args.direct else ': focus operator invocation')
                                + ' preserves frames, screens, editor identity and source context')
        yield from close_panels()
        yield from wait_for(lambda: not viewport_focus._retired, 'Unused focus workspace was not removed')
        assert not any(ws.get(viewport_focus.MARKER) for ws in bpy.data.workspaces)
        assert original in list(bpy.data.workspaces)
        assert ordinary_workspaces <= {w.as_pointer() for w in bpy.data.workspaces}
    for host in hosts:
        assert not host._windows and not host._canvases
    # Keep an unrelated viewer in the focus workspace during load/disable cleanup.
    yield from space()
    yield from wait_for(lambda: bool(main.workspace.get(viewport_focus.MARKER))
                        and not viewport_focus.transition_pending(main), 'Final focus transition failed')
    before = {w.as_pointer() for w in bpy.context.window_manager.windows}
    with override(main, source_view()):
        if args.renderview_root:
            bpy.ops.renderview_pro.open('INVOKE_DEFAULT')
        else:
            view = bpy.context.preferences.view
            previous = view.render_display_type
            try:
                view.render_display_type = 'WINDOW'
                bpy.ops.render.view_show('INVOKE_DEFAULT')
            finally:
                view.render_display_type = previous
    viewer = next(w for w in bpy.context.window_manager.windows if w.as_pointer() not in before)
    state = snapshot([viewer])
    yield from space()
    yield from wait_for(lambda: main.workspace == original, 'Final focus restore failed')
    assert viewport_focus._retired
    viewport_focus.on_load()
    addon_utils.disable('blender_toolbar', default_set=True)
    check(state)
    assert not viewport_focus._retired and not viewport_focus._sessions
    assert not bpy.app.timers.is_registered(viewport_focus._retire_unused)
    assert ordinary_workspaces <= {w.as_pointer() for w in bpy.data.workspaces}
    with override(viewer):
        bpy.ops.wm.window_close()
    report['checks'].append('Nested Action/Menu z-order, close/reopen, source layer and deferred workspace cleanup')
    report['checks'].append('Load/disable cancels retirement without changing the unrelated viewer or ordinary workspaces')
    report['passed'] = True


steps = scenario()
started = monotonic()


def tick():
    try:
        assert monotonic() - started < 150, 'Scenario exceeded deadline'
        next(steps)
        return 0.2
    except StopIteration:
        pass
    except Exception:
        report['error'] = traceback.format_exc()
        print(report['error'], flush=True)
    report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('WINDOW_FOCUS_RESULT', json.dumps(report), flush=True)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(tick, first_interval=2)
