"""Blender main-thread adapter for optional startup and manual catalog checks."""

from pathlib import Path
import sys
from time import monotonic
from types import ModuleType

import addon_utils
import bpy

from .update_client import CatalogClient
from .update_inventory import discover
from .update_service import UpdateService
from ..storage import update_notifications

_service = None
_notice_deadline = 0.0


def _python_executable():
    names = ('python.exe',) if sys.platform == 'win32' else (f'python{sys.version_info.major}.{sys.version_info.minor}', 'python3', 'python')
    for prefix in (Path(sys.prefix), Path(sys.exec_prefix)):
        for name in names:
            candidate = prefix / 'bin' / name
            if candidate.is_file():
                return candidate
    raise OSError('Bundled Python executable is unavailable; check the studio catalog in your browser.')


def _inventory(identifiers):
    # Called by the timer/manual action only, never by the network helper.
    preferences = bpy.context.preferences
    repositories = [(repo.directory, repo.module, repo.enabled) for repo in preferences.extensions.repos]
    modules = dict(sys.modules)
    enabled = {name for name, module in modules.items()
               if isinstance(module, ModuleType) and vars(module).get('__addon_enabled__', False)}
    return discover(identifiers, addon_utils.paths(), repositories, modules, enabled)


def service():
    global _service
    if _service is None:
        state_path = Path(bpy.utils.user_resource('CONFIG')) / 'blender_toolbar/update-notifications.json'
        _service = UpdateService(lambda: CatalogClient(_python_executable()), _inventory, tuple(bpy.app.version),
                                 lambda: update_notifications.load(state_path),
                                 lambda history: update_notifications.save(state_path, history))
    return _service


def _redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()


def request(*, manual=False):
    global _notice_deadline
    current = service()
    if not getattr(bpy.app, 'online_access', True):
        current.close()
        current.message = 'Blender Online Access is disabled. Enable it in Preferences to check for updates.'
        return
    current.check(manual=manual)
    _notice_deadline = monotonic() + 30
    if current.busy and not bpy.app.timers.is_registered(_poll):
        bpy.app.timers.register(_poll, first_interval=0.2, persistent=True)


def _poll():
    current = _service
    if current is None:
        return None
    current.poll()
    _redraw()
    if current.pending_notice and bpy.app.background:
        current.pending_notice = ()
    if current.pending_notice and not bpy.app.background:
        window = next(iter(bpy.context.window_manager.windows), None)
        if window is not None:
            notice = current.pending_notice

            def draw(menu, _context):
                for row in notice:
                    menu.layout.label(text=row.release.name, icon='ERROR')
                    installed = ', '.join(dict.fromkeys(item.version or 'unknown' for item in row.compared_installations))
                    menu.layout.label(text=f'Installed {installed} → Stable {row.release.version}')
                menu.layout.operator('blender_toolbar.update_status', text='Review versions and downloads', icon='INFO')

            try:
                with bpy.context.temp_override(window=window):
                    bpy.context.window_manager.popup_menu(draw, title='Stable add-on updates available', icon='INFO')
            except RuntimeError:
                if monotonic() < _notice_deadline:
                    return 0.25
            else:
                current.acknowledge_notice()
        if current.pending_notice and monotonic() >= _notice_deadline:
            current.pending_notice = ()
    return 0.2 if current.busy or current.pending_notice else None


def _startup():
    from ..preferences.buttons import get_preferences
    preferences = get_preferences(bpy.context)
    if preferences is not None and preferences.startup_update_checks:
        request(manual=False)
    return None


def schedule_startup():
    from ..preferences.buttons import get_preferences
    preferences = get_preferences(bpy.context)
    if (not bpy.app.background and preferences is not None and preferences.startup_update_checks
            and not bpy.app.timers.is_registered(_startup)):
        bpy.app.timers.register(_startup, first_interval=5.0, persistent=True)


def preference_changed(preferences, _context):
    if preferences.startup_update_checks:
        schedule_startup()
    else:
        if bpy.app.timers.is_registered(_startup):
            bpy.app.timers.unregister(_startup)
        if _service is not None and not _service.manual:
            _service.close()
            if bpy.app.timers.is_registered(_poll):
                bpy.app.timers.unregister(_poll)


def shutdown():
    global _service
    for callback in (_startup, _poll):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    if _service is not None:
        _service.close()
        _service = None
