"""Test built standalone packages in factory Blender, before importing the toolbar."""

from pathlib import Path
from zipfile import ZipFile
import importlib
import json
import sys

import bpy
import addon_utils

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / 'dist' / 'tool-runtime'
PACKAGES = ('blender_material_browser', 'blender_render_controls', 'blender_object_renamer')
VERSIONS = {'blender_material_browser': '0.1.3', 'blender_render_controls': '0.1.4', 'blender_object_renamer': '0.1.4'}
for package in PACKAGES:
    with ZipFile(ROOT / 'dist' / 'tools' / f'{package}-{VERSIONS.get(package, "0.1.1")}.zip') as archive:
        assert all(name.startswith(package + '/') and '..' not in Path(name).parts for name in archive.namelist())
        archive.extractall(DESTINATION)
sys.path.insert(0, str(DESTINATION))
modules = [importlib.import_module(name) for name in PACKAGES]
assert 'blender_toolbar' not in sys.modules
report = {'blender': bpy.app.version_string, 'passed': False, 'checks': []}


def operator(package):
    return getattr(getattr(bpy.ops, package), 'open')


for module in modules:
    for _ in range(3):
        module.register()
        assert module.bl_info['version'] == {'blender_material_browser': (0, 1, 3), 'blender_render_controls': (0, 1, 4), 'blender_object_renamer': (0, 1, 4)}.get(module.__name__, (0, 1, 1))
        assert operator(module.__name__).get_rna_type()
        module.unregister()
        floating = importlib.import_module(module.__name__ + '._shared.floating')
        assert not floating._windows and not floating._canvases
        assert floating.on_load not in bpy.app.handlers.load_pre
        assert floating.after_load not in bpy.app.handlers.load_post
        assert floating.after_history not in bpy.app.handlers.undo_post
        assert floating.after_history not in bpy.app.handlers.redo_post
        assert not bpy.app.timers.is_registered(floating._maintain)
assert 'blender_toolbar' not in sys.modules
report['checks'].append('each standalone package registers/unregisters repeatedly without importing BlenderToolbar')

for module in modules:
    module.register()
assert len({importlib.import_module(m.__name__ + '._shared.floating').CANVAS_MARKER for m in modules}) == 3
material_actions = importlib.import_module('blender_material_browser.actions')
material = bpy.data.materials.new('Standalone Material')
unused = bpy.data.materials.new('Standalone Unused')
mesh = bpy.data.meshes.new('Standalone Fixture')
first = bpy.data.objects.new('Standalone A', mesh)
second = bpy.data.objects.new('Standalone B', mesh)
untouched = bpy.data.objects.new('Standalone Untouched', bpy.data.meshes.new('Standalone Other'))
for obj in (first, second, untouched):
    bpy.context.scene.collection.objects.link(obj)
mesh.materials.append(material)
assert dict(material_actions.scene_materials(bpy.context.scene))[material] == 2
assert unused not in dict(material_actions.scene_materials(bpy.context.scene))
assert unused in dict(material_actions.scene_materials(bpy.context.scene, True))
for obj in bpy.context.selected_objects:
    obj.select_set(False)
first.select_set(True)
second.select_set(True)
bpy.context.view_layer.objects.active = second
assert bpy.ops.blender_object_renamer.open('EXEC_DEFAULT', base_name='Independent') == {'FINISHED'}
assert second.name == 'Independent_001' and first.name == 'Independent_002'
assert untouched.name == 'Standalone Untouched'
assert bpy.ops.blender_object_renamer.open('EXEC_DEFAULT', base_name=' ') == {'CANCELLED'}
assert 'blender_toolbar' not in sys.modules
report['checks'].append('scene material discovery and selected rename work with all standalone tools and no toolbar')

sys.path.insert(0, str(ROOT))
import blender_toolbar
addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.actions.mesh_actions import ACTIONS, resolve_operator
from blender_toolbar.preferences.buttons import get_preferences, initialize, layout_snapshot
preferences = get_preferences(bpy.context)
initialize(preferences)
before = layout_snapshot(preferences)
for action, package in zip(('MATERIALS', 'RENDER_SETTINGS', 'RENAME_SELECTED'), PACKAGES):
    selected, error = resolve_operator(ACTIONS[action])
    assert error is None and selected.idname() == operator(package).idname()
    module = importlib.import_module(package)
    module.unregister()
    fallback, error = resolve_operator(ACTIONS[action])
    assert error is None and fallback.idname().startswith('BLENDER_TOOLBAR_OT_')
assert layout_snapshot(preferences) == before
addon_utils.disable('blender_toolbar', default_set=True)
report['checks'].append('toolbar prefers enabled tools, falls back when disabled, and preserves layout')
report['passed'] = True
(ROOT / 'dist/standalone-tools-runtime.json').write_text(json.dumps(report, indent=2))
print('STANDALONE_TOOLS_RUNTIME_PASSED', report)
