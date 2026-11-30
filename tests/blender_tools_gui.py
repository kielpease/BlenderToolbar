"""Exercise built independent tools in a disposable GUI, without BlenderToolbar."""

from pathlib import Path
from zipfile import ZipFile
import importlib
import json
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / 'dist/tool-gui'
PACKAGES = ('blender_material_browser', 'blender_render_controls', 'blender_object_renamer')
bpy.context.preferences.use_preferences_save = False
VERSIONS = {'blender_material_browser': '0.1.3', 'blender_render_controls': '0.1.4', 'blender_object_renamer': '0.1.4'}
for package in PACKAGES:
    with ZipFile(ROOT / 'dist/tools' / f'{package}-{VERSIONS.get(package, "0.1.1")}.zip') as archive:
        assert all(name.startswith(package + '/') and '..' not in Path(name).parts for name in archive.namelist())
        archive.extractall(DESTINATION)
sys.path.insert(0, str(DESTINATION))
modules = [importlib.import_module(name) for name in PACKAGES]
for module in modules:
    module.register()
hosts = [importlib.import_module(name + '._shared.floating') for name in PACKAGES]
assert 'blender_toolbar' not in sys.modules
window = bpy.context.window
viewport = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in viewport.regions if r.type == 'WINDOW')
material = bpy.data.materials.new('Independent Material Graph')
material.use_nodes = True
unused = bpy.data.materials.new('Independent Unused')
obj = window.view_layer.objects.active
obj.data.materials.append(material)
selection = {o.as_pointer() for o in bpy.context.selected_objects}
report = {'passed': False, 'blender': bpy.app.version_string, 'checks': [], 'engines': []}
render_class = importlib.import_module('blender_render_controls.ui').BLENDERTOOLBAR_RENDER_OT_render_controls
draw = render_class.draw


def capture(self, context):
    draw(self, context)
    if context.scene.render.engine not in report['engines']:
        report['engines'].append(context.scene.render.engine)


render_class.draw = capture
phase = 0


def owned_window(host):
    return next(w for w in bpy.context.window_manager.windows if w.as_pointer() in host._windows)


def panel_context(panel):
    area = panel.screen.areas[0]
    return bpy.context.temp_override(window=panel, area=area,
        region=next(r for r in area.regions if r.type == 'WINDOW'))


def tick():
    global phase
    try:
        with bpy.context.temp_override(window=window, area=viewport, region=region):
            if phase == 0:
                window.scene.render.engine = 'BLENDER_EEVEE'
                for package in PACKAGES:
                    with bpy.context.temp_override(window=window, area=viewport, region=region):
                        assert getattr(getattr(bpy.ops, package), 'open')('INVOKE_DEFAULT') == {'FINISHED'}
            elif phase == 1:
                assert len(bpy.context.window_manager.windows) == 4
                assert not hosts[0]._windows and all(len(h._windows) == 1 for h in hosts[1:])
                for package, tool_host in zip(PACKAGES[1:], hosts[1:]):
                    panel = owned_window(tool_host)
                    entry = tool_host._windows[panel.as_pointer()]
                    assert panel.screen.show_fullscreen
                    if entry.get('native_handle'):
                        native = importlib.import_module(package + '._shared.native_windows')
                        assert native.window_title(entry['native_handle']) == entry['owner'].bl_label
                    assert all(r.width <= 1 and r.height <= 1 for r in panel.screen.areas[0].regions if r.type in {'HEADER', 'FOOTER', 'UI'})
                material_graph = next(w for w in bpy.context.window_manager.windows
                    if w != window and all(w.as_pointer() not in h._windows for h in hosts))
                entries = material_graph.screen.blender_material_browser.entries
                assert material.name in {i.name for i in entries}
                assert unused.name not in {i.name for i in entries}
                assert 'BLENDER_EEVEE' in report['engines']
                render_panel = owned_window(hosts[1])
                with panel_context(render_panel):
                    hosts[1]._windows[render_panel.as_pointer()]['owner'].engine = 'CYCLES'
                assert window.scene.render.engine == 'CYCLES'
                # Open each engine UI explicitly: inactive native popup redraw
                # timing is unrelated to whether its RNA update changes scene data.
                hosts[1]._closing.add(render_panel.as_pointer())
                graph = material_graph
                with panel_context(graph):
                    material_actions = importlib.import_module('blender_material_browser.actions')
                    settings = graph.screen.blender_material_browser
                    settings.selected = next(i for i, item in enumerate(settings.entries) if item.name == material.name)
                report['graph'] = graph.as_pointer()
                assert graph.screen.areas[0].spaces.active.node_tree == material.node_tree
                assert selection == {o.as_pointer() for o in window.view_layer.objects if o.select_get()}
                report['checks'].append('all three standalone windows open without toolbar; material list and pinned graph preserve selection')
            elif phase == 2:
                assert not hosts[1]._windows
                assert bpy.ops.blender_render_controls.open('INVOKE_DEFAULT') == {'FINISHED'}
                material_actions = importlib.import_module('blender_material_browser.actions')
                assert not material_actions._fit_jobs
                rename_panel = owned_window(hosts[2])
                with panel_context(rename_panel):
                    hosts[2]._windows[rename_panel.as_pointer()]['owner'].base_name = 'Independent Renamed'
                    assert bpy.ops.blender_object_renamer.apply_panel() == {'FINISHED'}
                assert obj.name == 'Independent Renamed'
                report['checks'].append('both engines draw and edit actual scene; Rename Apply changes source selection')
            elif phase == 3:
                assert 'CYCLES' in report['engines']
                modules[0].unregister()
                assert not hosts[0]._windows
                assert len(hosts[1]._windows) == 1 and not hosts[2]._windows
                assert len(bpy.context.window_manager.windows) == 3  # source, render, native graph
                report['checks'].append('disabling Material Browser preserves Render Controls and native graph')
                render_panel = owned_window(hosts[1])
                render_panel.event_simulate(type='ESC', value='PRESS')
                render_panel.event_simulate(type='ESC', value='RELEASE')
            elif phase == 4:
                assert not hosts[1]._windows
                graph_pointer = report.pop('graph')
                graph = next(w for w in bpy.context.window_manager.windows if w.as_pointer() == graph_pointer)
                with panel_context(graph):
                    bpy.ops.wm.window_close()
                modules[0].register()
                assert bpy.ops.blender_material_browser.open('INVOKE_DEFAULT') == {'FINISHED'}
                assert not hosts[0]._windows
                modules[0].unregister()
                for module in modules[1:]:
                    module.unregister()
                for other in list(bpy.context.window_manager.windows):
                    if other != window:
                        with panel_context(other):
                            bpy.ops.wm.window_close()
                assert len(bpy.context.window_manager.windows) == 1
                for host in hosts:
                    assert not host._windows and not host._canvases
                    assert not bpy.app.timers.is_registered(host._maintain)
                assert 'blender_toolbar' not in sys.modules
                report['checks'].append('Escape and pending-disable cleanup affect only owned tool resources')
                report['passed'] = True
                (ROOT / 'dist/standalone-tools-gui.json').write_text(json.dumps(report, indent=2))
                print('STANDALONE_TOOLS_GUI_PASSED', report, flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 2.5
    except Exception as error:
        traceback.print_exc()
        report['error'] = repr(error)
        (ROOT / 'dist/standalone-tools-gui.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3)
