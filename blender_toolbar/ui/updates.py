"""Manual review and download links for validated stable catalog entries."""

import bpy

from ..actions import floating
from ..core.update_catalog import CatalogError, https_url, version_key
from ..integrations import updates


def _draw_update_summary(layout, rows):
    """Keep package names and version changes visible even in compact Setup."""
    needing_updates = [entry for entry in rows if entry.compatible and entry.newer]
    if not needing_updates:
        return
    summary = layout.box()
    heading = summary.row()
    heading.alert = True
    heading.label(text=f'Updates available: {len(needing_updates)} package(s)', icon='ERROR')
    for entry in needing_updates:
        versions = dict.fromkeys(item.version for item in entry.compared_installations
                                 if item.version is not None
                                 and version_key(item.version) < version_key(entry.release.version))
        summary.label(text=entry.release.name)
        summary.label(text=f'Installed {", ".join(versions)}  →  Stable {entry.release.version}', icon='FORWARD')


def draw_updates(layout, context, *, compact=False):
    current = updates.service()
    row = layout.row(align=True)
    check = row.row()
    check.enabled = not current.busy
    check.operator('blender_toolbar.check_updates', text='Check for updates', icon='FILE_REFRESH')
    if compact:
        row.operator('blender_toolbar.update_status', text='Versions and downloads', icon='INFO')
    layout.label(text=current.message)
    if current.history_warning:
        layout.label(text=current.history_warning, icon='INFO')
    _draw_update_summary(layout, current.rows)
    if compact:
        return
    # Preserve catalog order within each group, with actionable updates first.
    entries = sorted(current.rows, key=lambda entry: not (entry.compatible and entry.newer))
    for entry in entries:
        release = entry.release
        needs_update = entry.compatible and entry.newer
        box = layout.box()
        heading = box.row()
        heading.alert = needs_update
        heading.scale_y = 1.25
        heading.label(text=f'{release.name} — UPDATE AVAILABLE' if needs_update else release.name,
                      icon='ERROR' if needs_update else 'PACKAGE')
        available = box.row()
        available.scale_y = 1.2 if needs_update else 1.0
        available.label(text=f'Available stable: {release.version}', icon='CHECKMARK')
        if not entry.installed:
            box.label(text='Installed: not installed')
        for installed in sorted(entry.installed, key=lambda item: not item.enabled):
            inactive_duplicate = installed not in entry.compared_installations
            outdated = (needs_update and not inactive_duplicate and installed.version is not None
                        and version_key(installed.version) < version_key(release.version))
            version = box.row()
            version.alert = outdated
            version.scale_y = 1.2 if outdated else 1.0
            version.label(text=f'Installed: {installed.version or "unavailable"}'
                               + (' — update needed' if outdated else ''),
                          icon='ERROR' if outdated else 'INFO')
            box.label(text=f'{"Enabled" if installed.enabled else "Disabled"} · {installed.kind}')
            box.label(text=installed.module)
            if inactive_duplicate:
                box.label(text='Inactive duplicate — excluded while another copy is enabled', icon='INFO')
        box.label(text=release.compatibility_label + (' — compatible' if entry.compatible else ' — incompatible'))
        box.label(text=entry.status)
        download = box.row()
        download.enabled = entry.compatible
        download.operator('blender_toolbar.download_stable', text='Download for manual installation',
                          icon='URL').addon_id = release.identifier
    layout.label(text='Downloads open in your browser. Install ZIPs manually in Blender Preferences.')


class BLENDERTOOLBAR_OT_check_updates(bpy.types.Operator):
    bl_idname = 'blender_toolbar.check_updates'
    bl_label = 'Check for updates'
    bl_description = 'Check the published BlenderStudioSetup stable catalog; never install or enable add-ons'

    def execute(self, context):
        updates.request(manual=True)
        self.report({'INFO'}, updates.service().message)
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_update_status(bpy.types.Operator):
    bl_idname = 'blender_toolbar.update_status'
    bl_label = 'Stable Add-on Updates'
    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        # Startup menus originate in a timer, which may have no editor context.
        if context.area is None and context.window is not None:
            area = max(context.window.screen.areas, key=lambda item: item.width * item.height, default=None)
            if area is None:
                return {'CANCELLED'}
            region = next((item for item in area.regions if item.type == 'WINDOW'), None)
            with context.temp_override(area=area, region=region):
                return self.invoke(context, event)
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        return floating.show(self, context, width=960, confirm_text='Close')

    def draw(self, context):
        draw_updates(self.layout, context)

    @floating.close_on_finish
    def execute(self, context):
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_download_stable(bpy.types.Operator):
    bl_idname = 'blender_toolbar.download_stable'
    bl_label = 'Download stable add-on'
    bl_description = 'Open the catalog download link in your browser for manual installation'
    addon_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def execute(self, context):
        row = next((entry for entry in updates.service().rows if entry.release.identifier == self.addon_id), None)
        if row is None or not row.release.compatible(bpy.app.version):
            self.report({'WARNING'}, 'No compatible published download is available; check the catalog again.')
            return {'CANCELLED'}
        try:
            url = https_url(row.release.download_url)
        except CatalogError:
            self.report({'WARNING'}, 'The catalog download link is invalid.')
            return {'CANCELLED'}
        return bpy.ops.wm.url_open(url=url)


CLASSES = (BLENDERTOOLBAR_OT_check_updates, BLENDERTOOLBAR_OT_update_status,
           BLENDERTOOLBAR_OT_download_stable)
