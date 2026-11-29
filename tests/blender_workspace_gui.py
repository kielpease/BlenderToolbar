"""Factory GUI verification of automatic setup, idempotence and failure rollback."""

from pathlib import Path
from time import monotonic
import json
import sys

import bpy
import addon_utils

bpy.context.preferences.use_preferences_save = False

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'dist/Workspace-test-0.1.24.blend'))
window = bpy.context.window
module = addon_utils.enable('blender_toolbar', default_set=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'dist/Workspace-test-0.1.24.blend'))
window = bpy.context.window_manager.windows[0]
original = window.workspace
original_areas = [(a.type, a.x, a.y, a.width, a.height) for a in window.screen.areas]
from blender_toolbar.ui import workspace
from blender_toolbar.ui.text_host import is_toolbar

started = monotonic()
phase = 0
success_count = 0


def verify():
    global phase, success_count
    try:
        assert monotonic() - started < 30, workspace.status()
        if phase == 0:
            if monotonic() - started < 3 or workspace._jobs:
                return 0.5
            areas = list(window.screen.areas)
            hosts = [a for a in areas if is_toolbar(a.spaces.active)]
            assert len(hosts) == 1, workspace.status()
            host = hosts[0]
            assert host.x == min(a.x for a in areas)
            assert host.x + host.width == max(a.x + a.width for a in areas)
            assert host.y + host.height == max(a.y + a.height for a in areas)
            assert not host.spaces.active.show_region_header and not host.spaces.active.show_region_footer
            assert [(a.type, a.x, a.y, a.width, a.height) for a in original.screens[0].areas] == original_areas
            success_count = len(bpy.data.workspaces)
            with bpy.context.temp_override(window=window, area=host):
                assert workspace.setup_top_toolbar(bpy.context) == host
            assert len(bpy.data.workspaces) == success_count
            window.workspace = original
            phase = 1
        elif phase == 1:
            if window.workspace != original:
                return 0.5
            area = max(window.screen.areas, key=lambda a: a.width * a.height)
            with bpy.context.temp_override(window=window, area=area):
                workspace.setup_top_toolbar(bpy.context)
            workspace._jobs[window.as_pointer()]['height'] = 10000
            phase = 2
        elif phase == 2:
            if workspace._jobs or window.workspace != original:
                return 0.5
            assert len(bpy.data.workspaces) == success_count
            assert 'restored' in workspace.status()
            assert [(a.type, a.x, a.y, a.width, a.height) for a in original.screens[0].areas] == original_areas
            area = max(window.screen.areas, key=lambda a: a.width * a.height)
            with bpy.context.temp_override(window=window, area=area):
                workspace.setup_top_toolbar(bpy.context)
            assert workspace._jobs
            addon_utils.disable('blender_toolbar', default_set=True)
            assert not workspace._jobs
            assert not bpy.app.timers.is_registered(workspace._advance)
            assert not bpy.app.timers.is_registered(workspace.startup_setup)
            report = {'passed': True, 'blender': bpy.app.version_string,
                      'checks': ['fresh full-width top host', 'header/footer hidden', 'original unchanged',
                                 'idempotent reuse', 'failed clone removed and original restored', 'timer cleanup']}
            (ROOT / 'dist/workspace24-verification.json').write_text(json.dumps(report, indent=2))
            print('WORKSPACE_GUI_PASSED', report, flush=True)
            bpy.ops.wm.quit_blender()
            return None
        return 0.5
    except Exception as error:
        import traceback
        traceback.print_exc()
        (ROOT / 'dist/workspace24-verification.json').write_text(json.dumps({'passed': False, 'error': repr(error)}, indent=2))
        return None


bpy.app.timers.register(verify, first_interval=1)
