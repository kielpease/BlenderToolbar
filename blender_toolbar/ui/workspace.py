"""Create a top toolbar in a workspace copy through bounded GUI-ready steps."""

from time import monotonic
import bpy
from bpy.app.handlers import persistent

from ..preferences.buttons import current_layout, get_preferences
from .text_host import is_toolbar

_jobs = {}
_status = ''
_startup_checked = False


def status():
    return _status


def _hide_chrome(space):
    space.show_region_header = False
    space.show_region_footer = False
    space.show_region_ui = False


def _area(window, pointer):
    return next(a for a in window.screen.areas if a.as_pointer() == pointer)


def _hosts(window, marker=None):
    return [a for a in window.screen.areas if is_toolbar(a.spaces.active)
            and (marker is None or a.spaces.active.text.name == marker)]


def setup_top_toolbar(context):
    """Reuse a top host or start a bounded workspace-copy construction job."""
    global _status
    if bpy.app.background or context.window is None:
        raise ValueError('Workspace setup requires an interactive Blender window')
    window = context.window
    if window.as_pointer() in _jobs:
        return None
    areas = list(window.screen.areas)
    xmin, xmax = min(a.x for a in areas), max(a.x + a.width for a in areas)
    top_edge = max(a.y + a.height for a in areas)
    existing = next((a for a in _hosts(window) if abs(a.x - xmin) <= 1
                     and abs(a.x + a.width - xmax) <= 1
                     and abs(a.y + a.height - top_edge) <= 1), None)
    if existing:
        with context.temp_override(window=window, area=existing):
            _hide_chrome(existing.spaces.active)
        existing.tag_redraw()
        _status = 'Full-width top toolbar ready; header and footer are hidden.'
        return existing
    original = window.workspace
    before = {w.as_pointer() for w in bpy.data.workspaces}
    with context.temp_override(window=window):
        result = bpy.ops.workspace.duplicate()
    created = next((w for w in bpy.data.workspaces if w.as_pointer() not in before), None)
    if 'FINISHED' not in result or created is None:
        raise ValueError('Blender could not duplicate the current workspace')
    created.name = 'BlenderToolbar'
    window.workspace = created
    layout = current_layout(context)
    scale = context.preferences.system.ui_scale or 1.0
    _jobs[window.as_pointer()] = {
        'original': original.as_pointer(), 'created': created.as_pointer(), 'phase': 'ACTIVATE',
        'xmin': xmin, 'xmax': xmax, 'scale': scale, 'deadline': monotonic() + 20,
        'height': max(40, round(((layout.button_height if layout else 24) + 12) * scale)),
    }
    _status = 'Creating a full-width toolbar in a workspace copy...'
    if not bpy.app.timers.is_registered(_advance):
        bpy.app.timers.register(_advance, first_interval=0.2)
    return None


def _advance_one(context, window, job):
    """Do one screen edit, then let Blender refresh geometry before the next."""
    phase = job['phase']
    if phase != 'ACTIVATE' and window.workspace.as_pointer() != job['created']:
        raise ValueError('The workspace was changed during setup')
    if monotonic() > job['deadline']:
        raise ValueError('Workspace setup timed out')
    if phase == 'ACTIVATE':
        if window.workspace.as_pointer() != job['created']:
            return False
        areas = list(window.screen.areas)
        edge = max(a.y + a.height for a in areas)
        top = sorted((a for a in areas if abs(a.y + a.height - edge) <= 1), key=lambda a: a.x)
        if (abs(top[0].x - job['xmin']) > 1 or abs(top[-1].x + top[-1].width - job['xmax']) > 1
                or any(a.height < job['height'] + 64 * job['scale'] for a in top)):
            raise ValueError('The top edge cannot be split safely')
        # A copied old bottom/partial host must not become a second toolbar.
        # Only the copied spaces change; the original workspace/marker survives.
        for old_host in _hosts(window):
            with context.temp_override(area=old_host):
                old_host.spaces.active.text = None
                old_host.spaces.active.show_region_header = True
                old_host.spaces.active.show_region_footer = True
        marker = bpy.data.texts.new('BlenderToolbar Host')
        marker['blender_toolbar_host'] = 1
        job.update(top=[a.as_pointer() for a in top], index=0, marker=marker.name, phase='SPLIT')
    elif phase == 'SPLIT':
        area = _area(window, job['top'][job['index']])
        before = {a.as_pointer() for a in window.screen.areas}
        with context.temp_override(area=area):
            result = bpy.ops.screen.area_split(direction='HORIZONTAL', factor=(area.height - job['height']) / area.height)
        if 'FINISHED' not in result:
            raise ValueError('Could not split the toolbar strip')
        added = next(a for a in window.screen.areas if a.as_pointer() not in before)
        job.update(pair=(area.as_pointer(), added.as_pointer()), phase='CONFIGURE')
    elif phase == 'CONFIGURE':
        strip = max((_area(window, p) for p in job['pair']), key=lambda a: a.y)
        if 'baseline' not in job:
            job['baseline'] = strip.y
        with context.temp_override(area=strip):
            strip.type = 'TEXT_EDITOR'
            strip.spaces.active.text = bpy.data.texts[job['marker']]
            _hide_chrome(strip.spaces.active)
        job['index'] += 1
        job['phase'] = 'SPLIT' if job['index'] < len(job['top']) else 'JOIN'
    elif phase == 'JOIN':
        strips = sorted(_hosts(window, job['marker']), key=lambda a: a.x)
        if len(strips) == 1:
            host = strips[0]
            if abs(host.x - job['xmin']) > 1 or abs(host.x + host.width - job['xmax']) > 1:
                raise ValueError('The completed toolbar does not span the window')
            host.tag_redraw()
            return True
        if len(strips) < 2:
            raise ValueError('The new toolbar strips disappeared')
        left, right = strips[:2]
        job['join_count'] = len(strips)
        with context.temp_override(area=left):
            bpy.ops.screen.area_join(source_xy=(right.x + right.width // 2, right.y + right.height // 2),
                                      target_xy=(left.x + left.width // 2, left.y + left.height // 2))
        job['phase'] = 'VERIFY_JOIN'
    elif phase == 'VERIFY_JOIN':
        if len(_hosts(window, job['marker'])) != job['join_count'] - 1:
            raise ValueError('Blender could not join the toolbar strips')
        job['phase'] = 'JOIN'
    return False


def _restore(window, job, discard=False):
    if window.workspace.as_pointer() not in {job['original'], job['created']}:
        return
    original = next((w for w in bpy.data.workspaces if w.as_pointer() == job['original']), None)
    if original is not None:
        if discard and window.workspace.as_pointer() == job['created']:
            with bpy.context.temp_override(window=window, area=None, region=None):
                bpy.ops.workspace.delete()
        window.workspace = original


def _advance():
    global _status
    context = bpy.context
    for key, job in list(_jobs.items()):
        window = next((w for w in context.window_manager.windows if w.as_pointer() == key), None)
        if window is None:
            _jobs.pop(key, None)
            continue
        try:
            area = max(window.screen.areas, key=lambda a: a.width * a.height)
            with context.temp_override(window=window, area=area):
                done = _advance_one(context, window, job)
            if done:
                _jobs.pop(key, None)
                _status = 'Top toolbar ready. Save Startup File to keep the new workspace.'
                print('BlenderToolbar:', _status)
        except (RuntimeError, ValueError, StopIteration, ReferenceError) as error:
            _restore(window, job, discard=True)
            _jobs.pop(key, None)
            _status = f'Setup stopped; original workspace restored: {error}'
            print('BlenderToolbar:', _status)
    return 0.2 if _jobs else None


class BLENDERTOOLBAR_OT_setup_workspace(bpy.types.Operator):
    bl_idname = 'blender_toolbar.setup_workspace'
    bl_label = 'Set Up Full-Width Top Toolbar'

    def execute(self, context):
        try:
            if context.area is not None and context.area.type == 'PREFERENCES':
                target = next((w for w in context.window_manager.windows if w != context.window
                               and any(a.type == 'VIEW_3D' or is_toolbar(a.spaces.active) for a in w.screen.areas)), None)
                if target is None:
                    raise ValueError('Open a main Blender window before setting up its toolbar')
                area = max(target.screen.areas, key=lambda a: a.width * a.height)
                with context.temp_override(window=target, area=area):
                    setup_top_toolbar(context)
            else:
                setup_top_toolbar(context)
        except (RuntimeError, ValueError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, status())
        return {'FINISHED'}


def startup_setup():
    """Start once after GUI initialization, never a modal or perpetual watcher."""
    global _startup_checked
    _startup_checked = True
    if bpy.app.background:
        return None
    context = bpy.context
    preferences = get_preferences(context)
    if preferences is None or not preferences.auto_setup_workspace:
        return None
    window = next(iter(context.window_manager.windows), None)
    if window is None:
        return None
    area = max(window.screen.areas, key=lambda a: a.width * a.height)
    with context.temp_override(window=window, area=area):
        try:
            setup_top_toolbar(context)
        except (RuntimeError, ValueError) as error:
            print(f'BlenderToolbar: {error}')
    return None


def schedule_startup():
    """Schedule once for this enable, allowing an initial file load to finish first."""
    global _startup_checked
    _startup_checked = False
    after_load()


@persistent
def after_load(*_args):
    """Re-arm only an initial setup canceled by startup file loading."""
    if (not bpy.app.background and not _startup_checked
            and not bpy.app.timers.is_registered(startup_setup)):
        bpy.app.timers.register(startup_setup, first_interval=2.0)


@persistent
def cancel_startup_setup(*_args):
    """Remove timers/jobs on disable or file load, restoring incomplete workspaces."""
    for callback in (startup_setup, _advance):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    for window in bpy.context.window_manager.windows:
        job = _jobs.get(window.as_pointer())
        if job:
            _restore(window, job)
    _jobs.clear()
