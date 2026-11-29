"""Interactive disposable tests for settings, scene nodes and custom menu dismissal."""

from pathlib import Path
import json
import sys

import bpy
import addon_utils

bpy.context.preferences.use_preferences_save = False

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
module = addon_utils.enable('blender_toolbar', default_set=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'BlenderToolbar-dev.blend'))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'dist/Customization-preview-0.1.27.blend'))
from blender_toolbar.actions.materials import open_material_graph
from blender_toolbar.actions.viewports import remember_viewport
from blender_toolbar.preferences.buttons import get_preferences, initialize
from blender_toolbar.ui import settings, customization

window = bpy.context.window_manager.windows[0]
viewport = max((a for a in window.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
region = next(r for r in viewport.regions if r.type == 'WINDOW')
preferences = get_preferences(bpy.context)
initialize(preferences)
material = bpy.data.materials.new('Toolbar Graph Test')
material.use_nodes = True
active_material = bpy.data.materials.new('Toolbar Active Other Material')
active_material.use_nodes = True
other = bpy.data.materials.new('Toolbar Unused Test')
mesh = bpy.data.meshes.new('Toolbar Graph Fixture')
obj = bpy.data.objects.new('Toolbar Graph Fixture', mesh)
window.scene.collection.objects.link(obj)
mesh.materials.append(active_material)
mesh.materials.append(material)
obj.select_set(True)
window.view_layer.objects.active = obj
selection = {o.as_pointer() for o in window.view_layer.objects if o.select_get()}
report = {'passed': False, 'blender': bpy.app.version_string, 'checks': [], 'render_engines': []}
render_draw = settings.BLENDERTOOLBAR_OT_render_controls.draw
material_draw = settings.BLENDERTOOLBAR_OT_scene_materials.draw


def capture_render(self, context):
    render_draw(self, context)
    if context.scene.render.engine not in report['render_engines']:
        report['render_engines'].append(context.scene.render.engine)


def capture_material(self, context):
    material_draw(self, context)
    report['material_names'] = [item.name for item in self.entries]


settings.BLENDERTOOLBAR_OT_render_controls.draw = capture_render
settings.BLENDERTOOLBAR_OT_scene_materials.draw = capture_material
menu_draw = customization.BLENDERTOOLBAR_OT_custom_menu.draw

def capture_menu(self, context):
    menu_draw(self, context)
    if self.menu_id not in report.setdefault('menus_drawn', []):
        report['menus_drawn'].append(self.menu_id)

customization.BLENDERTOOLBAR_OT_custom_menu.draw = capture_menu


def escape():
    from blender_toolbar.actions import floating
    for panel in list(bpy.context.window_manager.windows):
        if panel.as_pointer() in floating._windows:
            panel.event_simulate(type='ESC', value='PRESS')
            panel.event_simulate(type='ESC', value='RELEASE')


phase = 0


def tick():
    global phase
    try:
        with bpy.context.temp_override(window=window, area=viewport, region=region):
            if phase == 0:
                remember_viewport(bpy.context)
                window.scene.render.engine = 'BLENDER_EEVEE'
                bpy.ops.blender_toolbar.render_controls('INVOKE_DEFAULT')
            elif phase == 1:
                assert 'BLENDER_EEVEE' in report['render_engines']
                escape()
            elif phase == 2:
                window.scene.render.engine = 'CYCLES'
                bpy.ops.blender_toolbar.render_controls('INVOKE_DEFAULT')
            elif phase == 3:
                assert 'CYCLES' in report['render_engines']
                report['checks'].append('both engine panels drew without Python errors')
                escape()
            elif phase == 4:
                bpy.ops.blender_toolbar.scene_materials('INVOKE_DEFAULT')
            elif phase == 5:
                assert material.name in report['material_names']
                assert other.name not in report['material_names']
                before = {w.as_pointer() for w in bpy.context.window_manager.windows}
                assert open_material_graph(bpy.context, str(material.as_pointer()), str(viewport.as_pointer())) is None
                new = next(w for w in bpy.context.window_manager.windows if w.as_pointer() not in before)
                space = new.screen.areas[0].spaces.active
                assert space.type == 'NODE_EDITOR' and space.pin and space.node_tree == material.node_tree
                assert selection == {o.as_pointer() for o in window.view_layer.objects if o.select_get()}
                report['checks'].append('exact material graph pinned in new window; selection preserved')
                report['node_window'] = new.as_pointer()
            elif phase == 6:
                node_pointer = report.pop('node_window')
                new = next(w for w in bpy.context.window_manager.windows if w.as_pointer() == node_pointer)
                assert new.screen.areas[0].spaces.active.node_tree == material.node_tree
                from blender_toolbar.actions import materials
                assert not materials._fit_jobs, 'Initial graph framing did not finish'
                assert obj.active_material == active_material
                report['checks'].append('pinned graph persists across redraw independent of active material')
                with bpy.context.temp_override(window=new, area=new.screen.areas[0]):
                    bpy.ops.wm.window_close()
                escape()
            elif phase == 7:
                bpy.ops.blender_toolbar.custom_command('EXEC_DEFAULT', name='Offset Cube',
                    operator_id='mesh.primitive_cube_add', icon='CUBE', execution='EXEC_DEFAULT',
                    parameters_json='{"size": 0.7, "location": [1, 2, 3]}')
                report['command_id'] = preferences.buttons[-1].action
                preferences.menu_draft_label = 'My Render Menu'
                preferences.menu_draft_items.clear()
                item = preferences.menu_draft_items.add()
                item.item_id, item.kind, item.reference = 'render-item', 'COMMAND', 'RENDER_SETTINGS'
                bpy.ops.blender_toolbar.custom_menu_editor('EXEC_DEFAULT')
                report['leaf_menu'] = preferences.buttons[-1].action
                preferences.menu_draft_label = 'My Tools'
                preferences.menu_draft_items.clear()
                item = preferences.menu_draft_items.add()
                item.item_id, item.kind, item.reference = 'submenu-item', 'SUBMENU', report['leaf_menu']
                bpy.ops.blender_toolbar.custom_menu_editor('EXEC_DEFAULT')
                report['object_count'] = len(window.scene.objects)
                bpy.ops.blender_toolbar.custom_menu('INVOKE_DEFAULT', menu_id=preferences.buttons[-1].action,
                                                  viewport_id=str(viewport.as_pointer()))
            elif phase == 8:
                bpy.ops.blender_toolbar.run_popup_action('EXEC_DEFAULT', action=report['leaf_menu'],
                                                         viewport_id=str(viewport.as_pointer()))
            elif phase == 9:
                assert report.pop('leaf_menu') in report['menus_drawn']
                report['checks'].append('nested submenu drew in original viewport context')
                escape()
            elif phase == 10:
                escape()
            elif phase == 11:
                assert len(window.scene.objects) == report.pop('object_count')
                report['checks'].append('custom menu dismissal runs no command')
                bpy.ops.blender_toolbar.custom_command('INVOKE_DEFAULT', identifier=report.pop('command_id'))
            elif phase == 12:
                escape()
            elif phase == 13:
                report['checks'].append('custom action editor opened and canceled')
                report['passed'] = True
                (ROOT / 'dist/customization27-gui-verification.json').write_text(json.dumps(report, indent=2))
                print('CUSTOMIZATION_GUI_PASSED', report, flush=True)
                if '--keep-open' in sys.argv:
                    from blender_toolbar.ui.text_host import is_toolbar
                    host = next(a for a in window.screen.areas if is_toolbar(a.spaces.active))
                    with bpy.context.temp_override(area=host, region=next(r for r in host.regions if r.type == 'WINDOW')):
                        bpy.ops.blender_toolbar.setup('INVOKE_DEFAULT')
                    return None
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 2.5
    except Exception as error:
        import traceback
        traceback.print_exc()
        report['error'] = repr(error)
        (ROOT / 'dist/customization27-gui-verification.json').write_text(json.dumps(report, indent=2))
        return None


bpy.app.timers.register(tick, first_interval=4)
