"""Remember explicit viewport interaction without a modal watcher or timer."""

import bpy
from bpy.app.handlers import persistent

# Store integers only. Resolve them against the current screen before every action.
_targets: dict[int, tuple[int, int]] = {}


@persistent
def clear_targets(_unused=None) -> None:
    """Forget targets when files load and when the add-on is disabled."""
    _targets.clear()


def remember_viewport(context) -> None:
    """Remember the viewport receiving a click or navigation event in this window."""
    _targets[context.window.as_pointer()] = (
        context.screen.as_pointer(), context.area.as_pointer(),
    )


def resolve_viewport(context):
    """Prefer recent input, otherwise choose the main viewport on this screen."""
    viewports = [(area, region) for area in context.screen.areas if area.type == 'VIEW_3D'
                 for region in area.regions if region.type == 'WINDOW']
    target = _targets.get(context.window.as_pointer())
    viewport = next((pair for pair in viewports if target == (
        context.screen.as_pointer(), pair[0].as_pointer())), None)
    if viewport is None:
        viewport = max(viewports, key=lambda pair: (
            pair[0].spaces.active.region_3d.view_perspective != 'CAMERA',
            pair[0].width * pair[0].height, -pair[0].x, pair[0].y), default=None)
    if viewport is None:
        return None, 'This action needs a 3D Viewport in the current workspace'
    return viewport, None


class BLENDERTOOLBAR_OT_remember_viewport(bpy.types.Operator):
    """Observe viewport input and let Blender continue processing the same event."""

    bl_idname = 'blender_toolbar.remember_viewport'
    bl_label = 'Remember Toolbar Viewport'
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return (context.window is not None and context.area is not None
                and context.area.type == 'VIEW_3D' and context.region is not None
                and context.region.type == 'WINDOW')

    def invoke(self, context, event):
        remember_viewport(context)
        return {'PASS_THROUGH'}
