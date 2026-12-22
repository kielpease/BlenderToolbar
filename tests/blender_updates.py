"""Offline update adapter/UI checks in the runner's disposable Blender profile."""

import json
from pathlib import Path
import subprocess
import sys
import threading
from unittest.mock import patch

import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.core.update_catalog import Installation
from blender_toolbar.integrations import updates
from blender_toolbar.integrations.update_client import CatalogClient
from blender_toolbar.integrations.update_service import UpdateService
from blender_toolbar.preferences.buttons import get_preferences
from blender_toolbar.ui import updates as updates_ui
from blender_toolbar.actions import floating

payload = (ROOT / 'tests/fixtures/studio_catalog_v1.json').read_bytes()
main_thread = threading.get_ident()
history = {}
draws = []


def inventory(ids):
    assert threading.get_ident() == main_thread
    # Current toolbar is newer than the fixture, a disabled package is older,
    # and four entries are missing. Only the older installed package may alert.
    actual = updates._inventory(ids)
    toolbar = next(item for item in actual if item.identifier == 'blender_toolbar')
    assert toolbar.version == '1.0.12' and toolbar.enabled
    return (toolbar, Installation('spline_maker', 'spline_maker', '1.0', False))


class Client:
    def start(self):
        assert threading.get_ident() == main_thread
    def poll(self):
        assert threading.get_ident() == main_thread
        return payload, ''
    def close(self):
        pass


def controller():
    return UpdateService(Client, inventory, bpy.app.version, lambda: dict(history),
                         lambda value: history.update(value))


# Reproduce the user's Spline installation: current active extension plus an old
# disabled extension in another repository. Neither manual nor startup checks
# should announce an update, while both copies remain visible in the review UI.
def spline_copies(ids):
    return (Installation('spline_maker', 'bl_ext.blender_org.spline_maker', '1.2.4', True, 'Extension'),
            Installation('spline_maker', 'bl_ext.user_default.spline_maker', '0.15.2', False, 'Extension'))


for manual in (False, True):
    duplicate_service = UpdateService(Client, spline_copies, bpy.app.version, lambda: {}, lambda value: None)
    duplicate_service.check(manual=manual)
    duplicate_service.poll()
    spline = next(row for row in duplicate_service.rows if row.release.identifier == 'spline_maker')
    assert len(spline.installed) == 2 and spline.status == 'Up to date'
    assert '0 compatible update(s)' in duplicate_service.message
    assert not duplicate_service.pending_notice


preferences = get_preferences(bpy.context)
assert not preferences.startup_update_checks
assert not bpy.app.timers.is_registered(updates._startup)
assert updates._python_executable().is_file()
updates._service = controller()

# Manual check uses the registered operator and timer, without a network request.
with patch.object(updates, 'bpy', wraps=bpy) as adapter:
    adapter.app.online_access = True
    assert bpy.ops.blender_toolbar.check_updates() == {'FINISHED'}
assert bpy.app.timers.is_registered(updates._poll)
bpy.app.timers.unregister(updates._poll)
assert updates._poll() is None
assert len(updates.service().rows) == 6
assert not updates.service().pending_notice and not history
assert updates.service().rows[1].installed[0].enabled is False
assert not updates.service().rows[2].installed

# Online Access is respected without starting a client or touching the browser.
with patch.object(updates, 'bpy', wraps=bpy) as adapter:
    adapter.app.online_access = False
    updates.request(manual=True)
assert not updates.service().busy
assert 'Online Access is disabled' in updates.service().message

# Registered download action resolves a validated catalog ID, not an arbitrary URL.
with patch.object(updates_ui, 'bpy', wraps=bpy) as adapter:
    adapter.app.version = bpy.app.version
    adapter.ops.wm.url_open.return_value = {'FINISHED'}
    assert bpy.ops.blender_toolbar.download_stable(addon_id='blender_toolbar') == {'FINISHED'}
    adapter.ops.wm.url_open.assert_called_once_with(url=updates.service().rows[0].release.download_url)
    assert bpy.ops.blender_toolbar.download_stable(addon_id='missing_catalog_id') == {'CANCELLED'}
    adapter.ops.wm.url_open.assert_called_once()

# A real child process returns a fixture envelope. It has no Blender imports or
# network access, and the UI timer keeps ticking while it starts.
child = ROOT / 'dist/update-fixture-helper.py'
child.write_text('import json, pathlib, sys\n'
                 f'payload = pathlib.Path({str(ROOT / "tests/fixtures/studio_catalog_v1.json")!r}).read_text(encoding="utf-8-sig")\n'
                 'pathlib.Path(sys.argv[1]).write_text(json.dumps({"payload": payload, "error": ""}), encoding="utf-8")\n',
                 encoding='utf-8')


def launch(command, **kwargs):
    assert command[1] == '-I'
    return subprocess.Popen([command[0], '-I', str(child), command[-1]], **kwargs)


process_client = CatalogClient(updates._python_executable(), popen=launch)
process_client.start()
ticks = 0
stage = 0
original_draw = updates_ui.BLENDERTOOLBAR_OT_update_status.draw


def draw(self, context):
    assert threading.get_ident() == main_thread
    original_draw(self, context)
    draws.append(True)


updates_ui.BLENDERTOOLBAR_OT_update_status.draw = draw


def step():
    global ticks, stage
    ticks += 1
    assert ticks < 150, 'Update UI/process test timed out'
    if stage == 0:
        response = process_client.poll()
        if response is None:
            return 0.1
        assert not response[1] and json.loads(response[0])['status'] == 'published'
        assert ticks >= 1
        updates._service = controller()
        updates.service().check()
        # Real popup rendering in GUI mode; background intentionally drops alerts.
        assert updates._poll() is None
        assert not updates.service().pending_notice
        if not bpy.app.background:
            assert history == {'spline_maker': '1.2.4'}
            updates._service = controller()
            updates.service().check()
            assert updates._poll() is None
            assert not updates.service().pending_notice
            # The review window must use Setup's full-width host even when
            # other tool windows are configured to use the narrow sidebar.
            preferences.popup_host = 'SIDEBAR'
            bpy.ops.blender_toolbar.update_status('INVOKE_DEFAULT')
            stage = 1
            return 0.5
        stage = 2
    if stage == 1:
        if not draws:
            return 0.2  # Native window resize and inner invocation are deferred.
        entry = next(value for value in floating._windows.values()
                     if value['operator'] == 'blender_toolbar.update_status')
        assert entry['host'] == 'PROPERTIES'
        assert preferences.popup_host == 'SIDEBAR'
        stage = 2
    if stage == 2:
        # Disabling must cancel both startup and polling timers, including a
        # delayed response. Re-enabling must remain clean and opt-in by default.
        preferences.startup_update_checks = True
        if not bpy.app.background:
            assert bpy.app.timers.is_registered(updates._startup)
        bpy.app.timers.register(updates._poll, first_interval=30)
        addon_utils.disable('blender_toolbar', default_set=True)
        assert not bpy.app.timers.is_registered(updates._poll)
        assert not bpy.app.timers.is_registered(updates._startup)
        assert updates._service is None
        addon_utils.enable('blender_toolbar', default_set=True)
        addon_utils.disable('blender_toolbar', default_set=True)
        print('UPDATE CHECKS PASSED', bpy.app.version_string, 'UI draws:', len(draws), 'timer ticks:', ticks, flush=True)
        bpy.ops.wm.quit_blender()
        return None


def checked_step():
    try:
        return step()
    except Exception:
        import traceback
        traceback.print_exc()
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(checked_step, first_interval=0.1)
if bpy.app.background:
    # Blender background exits without an event loop; invoke the process polling
    # check through a bounded local loop. The actual GUI test uses timer ticks.
    import time
    while step() is not None:
        time.sleep(0.1)
