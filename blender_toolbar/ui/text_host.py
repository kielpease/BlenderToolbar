"""Prototype a saved, opt-in toolbar area using a Text Editor host."""

import blf
import bpy
from ..actions import floating
import gpu
from math import ceil, cos, sin, tau
from gpu_extras.batch import batch_for_shader

from ..actions.mesh_actions import ACTIONS, run_action
from ..icons.geometry import ICON_LINES
from ..icons import native as native_icons
from ..preferences.buttons import (
    configured_buttons, current_layout, get_preferences, initialize,
    save_layout,
)
from .setup import draw_setup
from . import tooltips


_MARKER = "blender_toolbar_host"
_BUTTON_LABEL = "Add Cube"
_hover = {}
_BACKGROUND = (0.13, 0.13, 0.13, 1)


def is_toolbar(space):
    """Return whether the space displays a toolbar marker saved with the file."""
    if space is None or space.type != "TEXT_EDITOR":
        return False
    text = space.text
    return (
        text is not None
        and text.get(_MARKER) == 1
        and len(text.lines) == 1
        and not text.lines[0].body
    )


class BLENDERTOOLBAR_OT_toggle_host(bpy.types.Operator):
    """Switch an empty Text Editor area into or out of toolbar mode."""

    bl_idname = "blender_toolbar.toggle_host"
    bl_label = "Toggle Toolbar Mode"

    @classmethod
    def poll(cls, context):
        space = context.space_data
        return (
            space is not None
            and space.type == "TEXT_EDITOR"
            and (space.text is None or is_toolbar(space))
        )

    def execute(self, context):
        space = context.space_data
        if is_toolbar(space):
            space.text = None
        else:
            marker = bpy.data.texts.new("BlenderToolbar Host")
            marker[_MARKER] = 1
            space.text = marker
        context.area.tag_redraw()
        return {"FINISHED"}


def _draw_header(self, context):
    if is_toolbar(context.space_data):
        self.layout.operator("blender_toolbar.toggle_host", text="Exit Toolbar Mode")
        self.layout.operator("blender_toolbar.setup")
    elif context.space_data.text is None:
        self.layout.operator("blender_toolbar.toggle_host", text="Use as Toolbar")


class BLENDERTOOLBAR_OT_setup(bpy.types.Operator):
    bl_idname = "blender_toolbar.setup"
    bl_label = "BlenderToolbar Setup"
    toolbar_height: bpy.props.IntProperty(default=0, options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return (is_toolbar(context.space_data) or floating.is_panel(context, cls.bl_idname)) and get_preferences(context) is not None

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        if event.type == 'RIGHTMOUSE' and event.value == 'PRESS':
            return {'FINISHED'}
        if is_toolbar(context.space_data):
            region = next((region for region in context.area.regions if region.type == 'WINDOW'), None)
            if region is not None:
                self.toolbar_height = region.height
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        initialize(get_preferences(context))
        return floating.show(
            self, context, width=960, confirm_text="Save Toolbar"
        )

    def draw(self, context):
        preferences = get_preferences(context)
        if self.toolbar_height:
            scale = context.preferences.system.ui_scale or 1.0
            needed = ceil((preferences.button_height + 8) * scale)
            self.layout.label(text=f"Toolbar content height when opened: {self.toolbar_height} px. "
                                   f"Needed for this button size: {needed} px.")
        draw_setup(self.layout, preferences)

    @floating.close_on_finish
    def execute(self, context):
        try:
            save_layout(get_preferences(context))
        except (OSError, ValueError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        return {"FINISHED"}


def _toolbar_layout(context):
    scale = context.preferences.system.ui_scale or 1.0
    region_height = context.region.height
    preferences = current_layout(context)
    button_height = preferences.button_height if preferences else 24
    height = min(button_height * scale, region_height - 8 * scale)
    right = context.region.width - 6 * scale
    if right <= 6 * scale or height < 16 * scale:
        return [], ()
    bottom = (region_height - height) / 2
    top = bottom + height
    visible = [(None, "", "SETUP", False, (6 * scale, bottom, 32 * scale, top))] if right >= 32 * scale else []
    buttons = configured_buttons(context)
    laid_out = []
    left = 44 * scale
    for label, action, icon, popup, kind in buttons:
        if kind == 'SEPARATOR':
            action, icon = 'SEPARATOR', 'SEPARATOR'
            width = (max(24, 16 + len(label) * 7) if label else 16) * scale
        else:
            if label:
                blf.size(0, min((preferences.font_size if preferences else 11) * scale, height * 0.8))
                icon_width = height * 0.78 + 3 * scale if icon != 'NONE' else 0
                width = max(height, 28 * scale, ceil(blf.dimensions(0, label)[0] + icon_width + 8 * scale))
            else:
                width = max(28 * scale, height)
        laid_out.append((action, label, icon, popup, (left, bottom, left + width, top)))
        left += width + 6 * scale

    actionable = [index for index, button in enumerate(buttons) if button[4] != 'SEPARATOR']
    needs_overflow = actionable and laid_out[actionable[-1]][4][2] > right
    limit = right
    if needs_overflow:
        overflow_left = max(6 * scale, right - 28 * scale)
        limit = overflow_left - 6 * scale
        if limit < 32 * scale:
            visible.clear()
    split = next((index for index, item in enumerate(laid_out) if item[4][2] > limit), len(laid_out))
    if needs_overflow:
        while split and buttons[split - 1][4] == 'SEPARATOR':
            split -= 1
    visible.extend(laid_out[:split])
    if needs_overflow:
        visible.append(('OVERFLOW', '?', 'NONE', False, (overflow_left, bottom, right, top)))
        return visible, buttons[split:]
    return visible, ()


def _open_overflow(context, hidden):
    def draw(menu, _context):
        for label, action, icon, popup, kind in hidden:
            if kind == 'SEPARATOR':
                menu.layout.separator()
                if label:
                    menu.layout.label(text=label)
                continue
            entry = ACTIONS.get(action)
            text = label or (entry.label if entry else action)
            artwork = native_icons.icon_value(icon)
            arguments = {'icon_value': artwork} if artwork else {}
            row = menu.layout.row()
            row.enabled = entry is not None
            operator = row.operator(BLENDERTOOLBAR_OT_overflow_action.bl_idname, text=text, **arguments)
            operator.action = action
            operator.popup = popup

    context.window_manager.popup_menu(draw, title="More Toolbar Actions")


class BLENDERTOOLBAR_OT_overflow_action(bpy.types.Operator):
    """Run a hidden toolbar button with its configured popup behavior."""

    bl_idname = "blender_toolbar.overflow_action"
    bl_label = "Run Toolbar Action"
    bl_options = {"INTERNAL"}

    action: bpy.props.StringProperty(options={'SKIP_SAVE'})
    popup: bpy.props.BoolProperty(options={'SKIP_SAVE'})

    def execute(self, context):
        error = run_action(context, 0, self.action, self.popup, record_undo=True)
        if error is not None:
            self.report({'WARNING'}, error)
            return {'CANCELLED'}
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_click_button(bpy.types.Operator):
    """Dispatch a click inside the prototype button."""

    bl_idname = "blender_toolbar.click_button"
    bl_label = _BUTTON_LABEL
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return (
            context.region is not None
            and context.region.type == "WINDOW"
            and is_toolbar(context.space_data)
        )

    def invoke(self, context, event):
        tooltips.clear()
        visible, hidden = _toolbar_layout(context)
        for action, _, _, popup, (left, bottom, right, top) in visible:
            if left <= event.mouse_region_x < right and bottom <= event.mouse_region_y < top:
                if event.value == 'PRESS':
                    return {'FINISHED'}
                if action == 'OVERFLOW':
                    _open_overflow(context, hidden)
                    return {'FINISHED'}
                if action == 'SEPARATOR':
                    return {'FINISHED'}
                if action is None:
                    result = bpy.ops.blender_toolbar.setup("INVOKE_DEFAULT")
                    return {"CANCELLED"} if "CANCELLED" in result else {"FINISHED"}
                error = run_action(context, event.mouse_x, action, popup, record_undo=True)
                if error is not None:
                    self.report({"WARNING"}, error)
                return {"FINISHED"}
        return {"PASS_THROUGH"}


class BLENDERTOOLBAR_OT_hover_button(bpy.types.Operator):
    bl_idname = "blender_toolbar.hover_button"
    bl_label = "Highlight Toolbar Button"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return BLENDERTOOLBAR_OT_click_button.poll(context)

    def invoke(self, context, event):
        key = context.window.as_pointer()
        area = context.area.as_pointer()
        x, y = event.mouse_region_x, event.mouse_region_y
        visible, _ = _toolbar_layout(context)
        index = next(
            (index for index, (_, _, _, _, (left, bottom, right, top)) in enumerate(visible)
             if left <= x < right and bottom <= y < top),
            None,
        )
        state = (area, index)
        if _hover.get(key) != state:
            _hover[key] = state
            context.area.tag_redraw()
        context.window.cursor_set("DEFAULT")
        if index is not None and visible[index][0] != 'OVERFLOW':
            action, _, _, popup, bounds = visible[index]
            tooltips.request(context, event, action, popup, bounds)
        else:
            tooltips.clear()
        return {"PASS_THROUGH"}


def _draw_rectangle(shader, bounds, color, radius=0):
    left, bottom, right, top = bounds
    radius = min(radius, (right - left) / 2, (top - bottom) / 2)
    if radius <= 0:
        vertices = ((left, bottom), (right, bottom), (left, top), (right, top))
        primitive = "TRI_STRIP"
    else:
        vertices = []
        for quarter, (x, y) in enumerate((
            (right - radius, top - radius), (left + radius, top - radius),
            (left + radius, bottom + radius), (right - radius, bottom + radius),
        )):
            for step in range(7):
                angle = (quarter + step / 6) * tau / 4
                vertices.append((x + radius * cos(angle), y + radius * sin(angle)))
        primitive = "TRI_FAN"
    shader.bind()
    shader.uniform_float("color", color)
    batch_for_shader(shader, primitive, {"pos": vertices}).draw(shader)




def _foreground(color):
    luminance = sum(channel * weight for channel, weight in zip(color, (0.2126, 0.7152, 0.0722)))
    value = 0.08 if luminance > 0.55 else 0.95
    return value, value, value, 1


def _draw_icon(shader, icon, left, center_y, size, color):
    shader.bind()
    if icon == "SETUP":
        # Setup intentionally uses a three-dot menu rather than the gear asset.
        center_x = left + size / 2
        radius = size * 0.09
        shader.uniform_float("color", color)
        for offset in (-0.34, 0, 0.34):
            y = center_y + offset * size
            vertices = [(center_x, y)] + [
                (center_x + cos(tau * step / 16) * radius,
                 y + sin(tau * step / 16) * radius) for step in range(17)
            ]
            batch_for_shader(shader, "TRIS", {"pos": vertices},
                             indices=[(0, step, step + 1) for step in range(1, 17)]).draw(shader)
        return
    if native_icons.draw(icon, left, center_y, size, color):
        return
    shader.bind()
    shader.uniform_float("color", color)
    for line in ICON_LINES.get(icon, ICON_LINES["CUBE"]):
        points = [(left + x * size, center_y + (y - 0.5) * size) for x, y in line]
        batch_for_shader(shader, "LINE_STRIP", {"pos": points}).draw(shader)


def _draw_toolbar():
    context = bpy.context
    if not is_toolbar(context.space_data):
        return
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    shader.bind()
    _draw_rectangle(shader, (0, 0, context.region.width, context.region.height), _BACKGROUND)
    preferences = current_layout(context)
    button_color = tuple(preferences.button_color) if preferences else (0.29, 0.29, 0.29)
    highlight = tuple(getattr(preferences, 'button_highlight_color', (0.432,) * 3))
    custom_color = getattr(preferences, 'custom_icon_color', False)
    icon_tint = (*preferences.icon_color, 1) if custom_color else None
    font = 0
    scale = context.preferences.system.ui_scale or 1.0
    radius = getattr(preferences, 'button_radius', 0) * scale
    font_size = preferences.font_size if preferences else 11
    hovered = _hover.get(context.window.as_pointer())
    area = context.area.as_pointer()
    visible, _ = _toolbar_layout(context)
    for index, (_, label, icon, _, bounds) in enumerate(visible):
        if icon == 'SEPARATOR':
            left, bottom, right, top = bounds
            _draw_rectangle(shader, (left + 3 * scale, bottom + 2 * scale, left + 4 * scale, top - 2 * scale), (0.55, 0.55, 0.55, 1))
            if label:
                blf.size(font, font_size * scale)
                blf.position(font, left + 10 * scale, (bottom + top - blf.dimensions(font, label)[1]) / 2, 0)
                blf.color(font, 0.75, 0.75, 0.75, 1)
                blf.draw(font, label)
            continue
        is_hovered = hovered == (area, index)
        color = _BACKGROUND[:3]
        if icon != "SETUP":
            color = highlight if is_hovered else button_color
            _draw_rectangle(shader, bounds, (*color, 1), radius)
        foreground = _foreground(color)
        left, bottom, right, top = bounds
        blf.size(font, min(font_size * scale, (top - bottom) * 0.8))
        icon_size = (top - bottom) * 0.78
        if not label:
            _draw_icon(shader, icon, (left + right - icon_size) / 2, (bottom + top) / 2,
                       icon_size, icon_tint or foreground)
            continue
        gap = 3 * scale if icon != 'NONE' else 0
        width, height = blf.dimensions(font, label)
        group_width = width + (icon_size + gap if icon != 'NONE' else 0)
        group_left = (left + right - group_width) / 2
        if icon != 'NONE':
            _draw_icon(shader, icon, group_left, (bottom + top) / 2, icon_size,
                       icon_tint or foreground)
            group_left += icon_size + gap
        blf.position(font, group_left, (bottom + top - height) / 2, 0)
        blf.color(font, *foreground)
        blf.draw(font, label)
