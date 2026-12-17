"""Expand only a viewport block in a disposable copy of its workspace."""

from time import monotonic

import bpy
from bpy.app.handlers import persistent

from ..core.viewport_layout import ViewRect, plan_joins
from .viewports import remember_viewport

MARKER = 'blender_toolbar_viewport_focus'
_sessions = {}
_requests = {}
_retired = {}
_shortcut = None
_status = ''
_ERRORS = (RuntimeError, ValueError, ReferenceError, StopIteration)
_REGION_FIELDS = ('view_location', 'view_rotation', 'view_distance',
                  'view_perspective', 'view_camera_offset', 'view_camera_zoom')
_SPACE_FIELDS = {'lens', 'clip_start', 'clip_end', 'lock_camera', 'use_local_camera',
                 'show_gizmo', 'show_gizmo_navigate', 'show_gizmo_tool', 'show_gizmo_context',
                 'show_region_header', 'show_region_tool_header', 'show_region_tools',
                 'show_region_ui', 'show_region_hud', 'show_region_asset_shelf',
                 'use_render_border', 'render_border_min_x', 'render_border_max_x',
                 'render_border_min_y', 'render_border_max_y', 'show_object_viewport_mesh',
                 'show_object_viewport_curve', 'show_object_viewport_camera',
                 'show_object_viewport_light', 'show_object_viewport_empty'}


def status():
    """Return the most recent focus transition outcome."""
    return _status


def transition_pending(window):
    """Return whether a focus change is queued or is rearranging the screen."""
    key = window.as_pointer()
    job = _sessions.get(key)
    return key in _requests or bool(job and job['phase'] != 'READY')


def _rect(area):
    return ViewRect(area.as_pointer(), area.x, area.y, area.width, area.height)


def _viewports(screen):
    return sorted((a for a in screen.areas if a.type == 'VIEW_3D'),
                  key=lambda a: (a.x, a.y))


def _workspace(pointer):
    return next((w for w in bpy.data.workspaces if w.as_pointer() == pointer), None)


def _area(screen, pointer):
    return next(a for a in screen.areas if a.as_pointer() == pointer)


def _center(area):
    return area.x + area.width // 2, area.y + area.height // 2


def _settings(source, allowed=None):
    """Snapshot writable scalar settings; nested RNA collections stay untouched."""
    values = {}
    for prop in source.bl_rna.properties:
        name = prop.identifier
        if allowed is not None and name not in allowed:
            continue
        if prop.is_readonly or prop.type not in {'BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'}:
            continue
        value = getattr(source, name)
        if prop.type == 'ENUM' and not value:
            continue
        values[name] = tuple(value) if getattr(prop, 'is_array', False) else value
    return values


def _capture_view(area):
    space = area.spaces.active
    return {'space': _settings(space, _SPACE_FIELDS), 'shading': _settings(space.shading),
            'overlay': _settings(space.overlay), 'camera': space.camera,
            'region': {name: (tuple(value) if hasattr(value, '__len__') and not isinstance(value, str) else value)
                       for name in _REGION_FIELDS
                       for value in (getattr(space.region_3d, name),)}}


def _apply_view(area, values):
    space = area.spaces.active
    failures = []
    for key, target in (('space', space), ('shading', space.shading), ('overlay', space.overlay)):
        for name, value in values[key].items():
            try:
                current = getattr(target, name)
                current = tuple(current) if hasattr(current, '__len__') and not isinstance(current, str) else current
                if current != value:
                    setattr(target, name, value)
            except (AttributeError, TypeError, ValueError, RuntimeError) as error:
                # Some RNA values become unavailable under a different render engine.
                failures.append(f'{key}.{name}: {error}')
    space.camera = values['camera']
    for name, value in values['region'].items():
        setattr(space.region_3d, name, value)
    if failures:
        print('BlenderToolbar: view settings unavailable:', '; '.join(failures))


def _protected(screen):
    return sorted((a.type, a.x, a.y, a.width, a.height)
                  for a in screen.areas if a.type != 'VIEW_3D')


def _origin(window, job=None):
    marker = window.workspace.get(MARKER)
    if job:
        original = _workspace(job['original'])
        if original:
            return original
    return bpy.data.workspaces.get(marker['original']) if marker else None


def restore(context, window, copy_view=True):
    """Restore the untouched original layout; also works after saving/reopening focus."""
    global _status
    key = window.as_pointer()
    job = _sessions.get(key)
    focus = window.workspace
    marker = focus.get(MARKER)
    original = _origin(window, job)
    if marker is None or original is None or original == focus:
        raise ValueError('The original workspace is unavailable; choose another workspace tab')
    values = None
    views = _viewports(window.screen)
    if copy_view and len(views) == 1 and (not job or job['phase'] == 'READY'):
        values = _capture_view(views[0])
    original_screen = next((s for s in original.screens
                            if job and s.as_pointer() == job['original_screen']), original.screens[0])
    targets = _viewports(original_screen)
    index = int(marker['viewport_index'])
    if values is not None and index < len(targets):
        _apply_view(targets[index], values)
    # Deleting a workspace immediately can replace the screens of independent
    # windows opened while focus was active, including Blender's Render window.
    if any(other != window and other.workspace == focus for other in context.window_manager.windows):
        window.workspace = original
        _retired[focus.as_pointer()] = {'source': key, 'phase': 'WAIT'}
        if not bpy.app.timers.is_registered(_retire_unused):
            bpy.app.timers.register(_retire_unused, first_interval=0.25)
    else:
        with context.temp_override(window=window, area=None, region=None):
            result = bpy.ops.workspace.delete()
        if 'FINISHED' not in result:
            raise ValueError('Blender could not remove its temporary focus workspace')
        window.workspace = original
    _sessions.pop(key, None)
    _status = 'Original viewport layout restored'


def _retire_unused():
    """Remove restored focus workspaces when their last secondary window closes."""
    context = bpy.context
    windows = tuple(context.window_manager.windows)
    active = {window.workspace.as_pointer() for window in windows}
    for pointer, job in tuple(_retired.items()):
        focus = _workspace(pointer)
        if focus is None:
            _retired.pop(pointer)
            continue
        window = next((candidate for candidate in windows if candidate.as_pointer() == job['source']), None)
        if window is None:
            job['phase'] = 'WAIT'
            job.pop('previous', None)
            window = next((candidate for candidate in windows if candidate.parent is None
                           and not candidate.screen.is_temporary), None)
        if window is None:
            continue
        if job['phase'] == 'WAIT':
            if pointer in active or window.screen.is_temporary or window.workspace.get(MARKER):
                continue
            # The delete operator uses the window's real workspace; overriding
            # context.workspace alone can delete the source layout instead.
            job.update(source=window.as_pointer(), previous=window.workspace.as_pointer(),
                       phase='ACTIVATE', deadline=monotonic() + 3)
            window.workspace = focus
            continue
        if job['phase'] == 'ACTIVATE':
            if window.workspace != focus:
                if monotonic() > job['deadline']:
                    print('BlenderToolbar: temporary focus workspace cleanup activation timed out')
                    _retired.pop(pointer)
                continue
            # A user may have opened another window during activation.
            if any(other != window and other.workspace == focus for other in windows):
                previous = _workspace(job['previous'])
                if previous is not None:
                    window.workspace = previous
                job['phase'] = 'WAIT'
                continue
            if not focus.get(MARKER):
                _retired.pop(pointer)
                continue
            with context.temp_override(window=window, area=None, region=None):
                assert context.workspace == focus
                result = bpy.ops.workspace.delete()
            if 'FINISHED' in result:
                previous = _workspace(job['previous'])
                if previous is not None:
                    window.workspace = previous
                # Deletion is queued by Blender; retain the identity until the
                # next event-loop turn confirms it has actually been removed.
                job['phase'] = 'DELETE'
                job['deadline'] = monotonic() + 3
            else:
                _retired.pop(pointer)
        elif job['phase'] == 'DELETE' and monotonic() > job['deadline']:
            print('BlenderToolbar: temporary focus workspace removal timed out')
            _retired.pop(pointer)
    return 0.25 if _retired else None


def toggle(context):
    """Start a bounded focus transition, or return to the original workspace."""
    global _status
    window = context.window
    if bpy.app.background or window is None or context.area is None:
        raise ValueError('Viewport focus requires an interactive Blender window')
    if window.workspace.get(MARKER):
        restore(context, window)
        return
    previous = _sessions.get(window.as_pointer())
    if previous is not None:
        created = _workspace(previous['created'])
        if created is not None:
            raise ValueError(f'Return to {created.name} and use the focus shortcut to restore it')
        _sessions.pop(window.as_pointer(), None)
    if context.area.type != 'VIEW_3D':
        raise ValueError('Place the mouse over the 3D Viewport to expand')
    if window.screen.is_temporary:
        raise ValueError('Restore Blender\'s maximized area before using viewport focus')
    if len(context.area.spaces.active.region_quadviews):
        raise ValueError('Exit Quad View before using viewport focus')
    views = _viewports(window.screen)
    if len(views) < 2:
        _status = 'This workspace already has a single 3D Viewport'
        return
    gap = max(4, round(4 * context.preferences.system.ui_scale))
    plan_joins([_rect(a) for a in views], context.area.as_pointer(),
               [_rect(a) for a in window.screen.areas if a.type != 'VIEW_3D'], gap)
    original = window.workspace
    index = views.index(context.area)
    before = {w.as_pointer() for w in bpy.data.workspaces}
    job = {'original': original.as_pointer(), 'original_screen': window.screen.as_pointer(),
           'index': index, 'phase': 'ACTIVATE', 'deadline': monotonic() + 10,
           'protected': _protected(window.screen), 'gap': gap}
    with context.temp_override(window=window):
        result = bpy.ops.workspace.duplicate()
    created = next((w for w in bpy.data.workspaces if w.as_pointer() not in before), None)
    if 'FINISHED' not in result or created is None:
        raise ValueError('Blender could not copy the workspace')
    created.name = f'{original.name} [Viewport]'
    created[MARKER] = {'original': original.name, 'viewport_index': index}
    job['created'] = created.as_pointer()
    _sessions[window.as_pointer()] = job
    window.workspace = created
    _status = 'Expanding viewport...'
    if not bpy.app.timers.is_registered(_advance):
        bpy.app.timers.register(_advance, first_interval=0.05)


def _advance_one(context, window, job):
    if monotonic() > job['deadline']:
        raise ValueError('Viewport focus timed out')
    if window.workspace.as_pointer() != job['created']:
        if job['phase'] == 'ACTIVATE':
            return
        raise ValueError('The workspace changed while expanding the viewport')
    if _protected(window.screen) != job['protected']:
        raise ValueError(f'Blender moved a protected editor; restoring original layout '
                         f'({job["protected"]!r} -> {_protected(window.screen)!r})')
    views = _viewports(window.screen)
    if job['phase'] == 'ACTIVATE':
        selected = views[job['index']].as_pointer()
        job.update(selected=selected, joins=plan_joins(
            [_rect(a) for a in views], selected,
            [_rect(a) for a in window.screen.areas if a.type != 'VIEW_3D'], job['gap']), phase='JOIN')
    if job['phase'] == 'VERIFY':
        if len(views) != job['count'] - 1:
            raise ValueError('Blender could not join the viewport areas')
        _area(window.screen, job['keep'])
        job['phase'] = 'JOIN'
    if not job['joins']:
        if len(views) != 1 or views[0].as_pointer() != job['selected']:
            raise ValueError('The selected viewport could not be preserved')
        job['phase'] = 'READY'
        with context.temp_override(window=window, area=views[0]):
            remember_viewport(context)
        return
    keep, remove = job['joins'].pop(0)
    source, target = _area(window.screen, keep), _area(window.screen, remove)
    with context.temp_override(window=window, area=source, region=None):
        result = bpy.ops.screen.area_join(source_xy=_center(source), target_xy=_center(target))
    if 'FINISHED' not in result:
        raise ValueError('Blender refused a viewport join')
    job.update(phase='VERIFY', count=len(views), keep=keep)


def _advance():
    global _status
    context = bpy.context
    pending = False
    for key, job in list(_sessions.items()):
        if job['phase'] == 'READY':
            continue
        window = next((w for w in context.window_manager.windows if w.as_pointer() == key), None)
        if window is None:
            _sessions.pop(key, None)
            continue
        try:
            _advance_one(context, window, job)
            if job['phase'] == 'READY':
                _status = 'Viewport expanded; use the focus shortcut to restore the original layout'
            else:
                pending = True
        except _ERRORS as error:
            if window.workspace.as_pointer() == job['created']:
                try:
                    restore(context, window, copy_view=False)
                except _ERRORS as restore_error:
                    _sessions.pop(key, None)
                    print(f'BlenderToolbar: return using the original workspace tab: {restore_error}')
            else:
                _sessions.pop(key, None)
            _status = f'Viewport focus stopped: {error}'
            print('BlenderToolbar:', _status)
    return 0.05 if pending else None


@persistent
def on_load(*_args):
    """Forget runtime identities; saved focus tags support returning after reload."""
    if bpy.app.timers.is_registered(_advance):
        bpy.app.timers.unregister(_advance)
    if bpy.app.timers.is_registered(_start_requests):
        bpy.app.timers.unregister(_start_requests)
    if bpy.app.timers.is_registered(_retire_unused):
        bpy.app.timers.unregister(_retire_unused)
    _requests.clear()
    _sessions.clear()
    _retired.clear()


def _start_requests():
    """Change screens after the originating keyboard event has finished dispatching."""
    global _status
    context = bpy.context
    for key, (screen_id, area_id) in list(_requests.items()):
        _requests.pop(key, None)
        window = next((w for w in context.window_manager.windows if w.as_pointer() == key), None)
        if window is None or window.screen.as_pointer() != screen_id:
            continue
        try:
            area = _area(window.screen, area_id)
            with context.temp_override(window=window, area=area, region=None):
                toggle(context)
        except _ERRORS as error:
            _status = f'Viewport focus stopped: {error}'
            print('BlenderToolbar:', _status)
    return None


def cleanup():
    """Restore focused windows and release the bounded transition timer on disable."""
    for callback in (_advance, _start_requests):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    _requests.clear()
    for window in list(bpy.context.window_manager.windows):
        if window.screen.is_temporary:
            # External render viewers and owned fullscreen panels may share
            # the workspace tag; they are not focused modeling windows.
            continue
        if window.workspace.get(MARKER) and window.workspace.as_pointer() not in _retired:
            try:
                restore(bpy.context, window)
            except _ERRORS as error:
                print(f'BlenderToolbar: focus cleanup: {error}')
    _sessions.clear()
    if bpy.app.timers.is_registered(_retire_unused):
        bpy.app.timers.unregister(_retire_unused)
    # Never leave a cleanup-driven workspace switch active on disable.
    for job in _retired.values():
        previous = _workspace(job.get('previous'))
        window = next((w for w in bpy.context.window_manager.windows
                       if w.as_pointer() == job['source']), None)
        if previous is not None and window is not None:
            window.workspace = previous
    _retired.clear()


def update_shortcut(preferences, _context):
    """Activate only this add-on's shortcut; preserve native/user keymap entries."""
    if _shortcut is not None:
        _shortcut.active = preferences.viewport_focus_spacebar
        _shortcut.type = preferences.viewport_focus_key


def register_shortcut(resources):
    """Use Screen Editing so an existing global Space maximize binding is superseded."""
    global _shortcut
    from ..preferences.buttons import current_layout, get_preferences
    config = bpy.context.window_manager.keyconfigs.addon
    if config is None:
        return
    keymap = config.keymaps.new(name='Screen Editing')
    _shortcut = keymap.keymap_items.new(BLENDERTOOLBAR_OT_viewport_focus.bl_idname,
                                       'SPACE', 'PRESS', head=True)
    prefs = get_preferences(bpy.context)
    saved = current_layout(bpy.context)
    _shortcut.active = getattr(saved, 'viewport_focus_spacebar', getattr(prefs, 'viewport_focus_spacebar', True))
    _shortcut.type = getattr(saved, 'viewport_focus_key', getattr(prefs, 'viewport_focus_key', 'SPACE'))
    resources.callback(_remove_shortcut, keymap, _shortcut)


def _remove_shortcut(keymap, item):
    global _shortcut
    keymap.keymap_items.remove(item)
    _shortcut = None


class BLENDERTOOLBAR_OT_viewport_focus(bpy.types.Operator):
    """Expand this 3D Viewport while keeping the toolbar and other editors visible."""

    bl_idname = 'blender_toolbar.viewport_focus'
    bl_label = 'Toggle Viewport Focus'

    @classmethod
    def poll(cls, context):
        return (context.window is not None and context.area is not None
                and context.area.type == 'VIEW_3D')

    def execute(self, context):
        try:
            toggle(context)
        except _ERRORS as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, status())
        return {'FINISHED'}

    def invoke(self, context, event):
        _requests[context.window.as_pointer()] = (context.screen.as_pointer(), context.area.as_pointer())
        if not bpy.app.timers.is_registered(_start_requests):
            bpy.app.timers.register(_start_requests, first_interval=0.05)
        return {'FINISHED'}
