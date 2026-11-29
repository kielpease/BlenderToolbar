"""Non-interactive hover help for the GPU toolbar, using supported draw hooks."""

from dataclasses import dataclass
from math import cos, sin, pi
from time import monotonic
import textwrap

import blf
import bpy
from bpy.app.handlers import persistent
import gpu
from gpu_extras.batch import batch_for_shader

from ..actions.mesh_actions import ACTIONS
from .tooltip_geometry import free_rectangles, place_box


@dataclass(frozen=True)
class HoverHelp:
    window: int
    screen: int
    host: int
    region: int
    bounds: tuple
    x: float
    y: float
    lines: tuple[str, ...]
    started: float


_pending = None
_visible = False
SPACE_TYPES = (
    bpy.types.SpaceView3D, bpy.types.SpaceTextEditor, bpy.types.SpaceProperties,
    bpy.types.SpaceOutliner, bpy.types.SpaceNodeEditor, bpy.types.SpaceImageEditor,
    bpy.types.SpaceDopeSheetEditor, bpy.types.SpaceGraphEditor,
    bpy.types.SpaceNLA, bpy.types.SpaceSequenceEditor, bpy.types.SpaceConsole,
    bpy.types.SpaceInfo, bpy.types.SpaceClipEditor, bpy.types.SpaceSpreadsheet,
)
VIEWPORT_OVERLAY_REGIONS = ('HEADER', 'TOOL_HEADER', 'UI', 'TOOLS', 'HUD')


def help_lines(action: str | None, popup: bool = False) -> tuple[str, ...]:
    """Describe the canonical command without guessing keyboard shortcuts."""
    if action is None:
        return ('BlenderToolbar Setup', 'Edit buttons, icons, separators and toolbar settings.')
    entry = ACTIONS.get(action)
    if entry is None:
        return ('Unavailable command',)
    lines = [entry.label, entry.description]
    if entry.mode:
        lines.append('Requires: ' + entry.mode.replace('_', ' ').title())
    if popup and not entry.properties_context and not entry.panel and not entry.menu_id:
        lines.append('Opens a command popup before running.')
    return tuple(lines)


def _redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()


@persistent
def clear(*_args):
    """Release pending help and its on-demand timer on load or disable."""
    global _pending, _visible
    changed = _pending is not None
    _pending, _visible = None, False
    if bpy.app.timers.is_registered(_reveal):
        bpy.app.timers.unregister(_reveal)
    if changed:
        _redraw()


def _reveal():
    global _visible
    state = _pending
    if state is None:
        return None
    window = next((w for w in bpy.context.window_manager.windows
                   if w.as_pointer() == state.window), None)
    if (window is None or window.screen.as_pointer() != state.screen
            or not any(a.as_pointer() == state.host for a in window.screen.areas)):
        # Returning None unregisters this callback; do not unregister it here.
        _discard()
        return None
    elapsed = monotonic() - state.started
    if elapsed >= 10:
        _discard()
        return None
    if elapsed >= 0.65 and not _visible:
        _visible = True
        _redraw()
    return 0.1


def _discard():
    global _pending, _visible
    _pending, _visible = None, False
    _redraw()


def available_space(area, region, scale):
    """Exclude overlapping headers, tool shelves, sidebars and redo panels."""
    obstacles = tuple((r.x - region.x, r.y - region.y,
                       r.x - region.x + r.width, r.y - region.y + r.height)
                      for r in area.regions if r.type != 'WINDOW'
                      and r.width > 2 and r.height > 2)
    return free_rectangles((0, 0, region.width, region.height), obstacles, 8 * scale)


def request(context, event, action, popup, bounds):
    """Schedule help only after a toolbar hover, never at application startup."""
    global _pending
    if not context.preferences.view.show_tooltips or action == 'SEPARATOR':
        clear()
        return
    scale = context.preferences.system.ui_scale or 1.0
    region = context.region
    window_bounds = (region.x + bounds[0], region.y + bounds[1],
                     region.x + bounds[2], region.y + bounds[3])
    lines = help_lines(action, popup)
    if (_pending is not None and _pending.window == context.window.as_pointer()
            and _pending.host == context.area.as_pointer()
            and _pending.bounds == window_bounds and _pending.lines == lines):
        return
    clear()
    # Choose an adjacent editor's main region with room for the whole box.
    # The thin toolbar host cannot contain a multi-line tooltip itself.
    candidates = [r for a in context.screen.areas
                  if type(a.spaces.active) in SPACE_TYPES
                  for r in a.regions if r.type == 'WINDOW'
                  and ((a.type == 'VIEW_3D' and a.width >= 260 * scale and a.height >= 110 * scale)
                       or any(rect[2] - rect[0] >= 240 * scale and rect[3] - rect[1] >= 90 * scale
                              for rect in available_space(a, r, scale)))]
    if not candidates:
        return
    def distance(r):
        return max(r.x - event.mouse_x, 0, event.mouse_x - r.x - r.width) ** 2 + max(
            r.y - event.mouse_y, 0, event.mouse_y - r.y - r.height) ** 2
    target = min(candidates, key=distance)
    _pending = HoverHelp(context.window.as_pointer(), context.screen.as_pointer(),
                         context.area.as_pointer(), target.as_pointer(), window_bounds,
                         window_bounds[0], window_bounds[1] - 4 * scale,
                         lines, monotonic())
    bpy.app.timers.register(_reveal, first_interval=0.65)


class BLENDERTOOLBAR_OT_dismiss_help(bpy.types.Operator):
    """Observe input without changing selection, tools or viewport targeting."""

    bl_idname = 'blender_toolbar.dismiss_help'
    bl_label = 'Dismiss Toolbar Tooltip'
    bl_options = {'INTERNAL'}

    def invoke(self, context, event):
        state = _pending
        if state is not None:
            left, bottom, right, top = state.bounds
            if (event.type != 'MOUSEMOVE' or context.window.as_pointer() != state.window
                    or not (left <= event.mouse_x < right and bottom <= event.mouse_y < top)):
                clear()
        return {'PASS_THROUGH'}


def _rounded_box(shader, left, bottom, width, height, radius, color):
    points = [(left + width / 2, bottom + height / 2)]
    for cx, cy, start in ((left + width - radius, bottom + height - radius, 0),
                          (left + radius, bottom + height - radius, 90),
                          (left + radius, bottom + radius, 180),
                          (left + width - radius, bottom + radius, 270)):
        for step in range(7):
            angle = (start + step * 15) * pi / 180
            points.append((cx + cos(angle) * radius, cy + sin(angle) * radius))
    points.append(points[1])
    shader.bind()
    shader.uniform_float('color', color)
    indices = [(0, index, index + 1) for index in range(1, len(points) - 1)]
    batch_for_shader(shader, 'TRIS', {'pos': points}, indices=indices).draw(shader)


def draw():
    """Draw help in its matching window and editor without taking input focus."""
    state = _pending
    context = bpy.context
    if (not _visible or state is None or context.region is None
            or context.window.as_pointer() != state.window
            or context.screen.as_pointer() != state.screen):
        return
    # One window-space box is painted into each participating viewport region.
    # POST_PIXEL runs after that region's native controls, so headers no longer
    # force the help box away from the button or cover its top lines.
    viewport_overlay = (context.area.type == 'VIEW_3D'
                        and any(r.as_pointer() == state.region for r in context.area.regions))
    if not viewport_overlay and context.region.as_pointer() != state.region:
        return
    scale = context.preferences.system.ui_scale or 1.0
    if viewport_overlay:
        area = context.area
        free = [(area.x + 4 * scale, area.y + 4 * scale,
                 area.x + area.width - 4 * scale, area.y + area.height - 4 * scale)]
        anchor = (state.x, state.y)
    else:
        free = available_space(context.area, context.region, scale)
        anchor = (state.x - context.region.x, state.y - context.region.y)
    if not free:
        return
    font = 0
    blf.size(font, 11 * scale)
    available_width = max(rect[2] - rect[0] for rect in free)
    max_chars = max(1, min(62, int((available_width - 20 * scale) / (6 * scale))))
    lines = [(line, index == 0) for index, paragraph in enumerate(state.lines)
             for line in textwrap.wrap(paragraph, max_chars)]
    pad, line_height = 10 * scale, 16 * scale
    width = max(blf.dimensions(font, line)[0] for line, _ in lines) + 2 * pad
    height = len(lines) * line_height + 2 * pad
    bounds = place_box(free, width, height, anchor)
    if bounds is None:
        return
    left, _, _, top = bounds
    if viewport_overlay:
        left -= context.region.x
        top -= context.region.y
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    previous = gpu.state.blend_get()
    gpu.state.blend_set('ALPHA')
    try:
        _rounded_box(shader, left + 2 * scale, top - height - 3 * scale,
                     width, height, 5 * scale, (0, 0, 0, 0.25))
        _rounded_box(shader, left, top - height, width, height, 5 * scale,
                     (0.055, 0.055, 0.055, 0.98))
        for index, (line, title) in enumerate(lines):
            value = 0.95 if title else 0.75
            blf.color(font, value, value, value, 1)
            blf.position(font, left + pad, top - pad - 11 * scale - index * line_height, 0)
            blf.draw(font, line)
    finally:
        gpu.state.blend_set(previous)
