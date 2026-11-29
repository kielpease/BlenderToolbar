"""Run in factory/background Blender: custom command policies and scene materials."""

from pathlib import Path
import json
import sys
import tempfile
from unittest.mock import patch

import bpy
import addon_utils

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
module = addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.actions import catalog
from blender_toolbar.actions.materials import scene_materials
from blender_toolbar.actions.mesh_actions import ACTIONS, MENUS, resolve_operator, run_action
from blender_toolbar.preferences import buttons

context = bpy.context
preferences = buttons.get_preferences(context)
buttons.initialize(preferences)
catalog.refresh_catalog()
assert len(catalog.search_operators(None, context, 'primitive_cube')) >= 1
assert not catalog.search_operators(None, context, 'text.run_script')
before = len(preferences.buttons)
assert bpy.ops.blender_toolbar.custom_command(
    'EXEC_DEFAULT', name='Small Offset Cube', operator_id='mesh.primitive_cube_add',
    execution='EXEC_DEFAULT', icon='CUBE', parameters_json='{"size": 0.5, "location": [2, 3, 4]}') == {'FINISHED'}
assert len(preferences.buttons) == before + 1
command_id = preferences.buttons[-1].action
entry = ACTIONS[command_id]
assert resolve_operator(entry)[1] is None
viewport = next(a for a in context.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in viewport.regions if r.type == 'WINDOW')
with context.temp_override(area=viewport, region=region):
    assert run_action(context, 0, command_id) is None
assert tuple(context.active_object.location) == (2, 3, 4)
assert abs(context.active_object.dimensions.x - 0.5) < 1e-6
snapshot = preferences.custom_data
for operator, props in [('mesh.primitive_cube_add', '{"size": "bad"}'), ('script.python_file_run', '{}')]:
    try:
        result = bpy.ops.blender_toolbar.custom_command('EXEC_DEFAULT', name='Bad', operator_id=operator,
                                                       execution='EXEC_DEFAULT', icon='CUBE', parameters_json=props)
        assert result == {'CANCELLED'}
    except RuntimeError as error:
        assert 'Error:' in str(error)
    assert preferences.custom_data == snapshot

preferences.menu_draft_label = 'My Test Menu'
preferences.menu_draft_items.clear()
item = preferences.menu_draft_items.add()
item.item_id, item.kind, item.reference = 'stable-item', 'COMMAND', command_id
assert bpy.ops.blender_toolbar.custom_menu_editor('EXEC_DEFAULT') == {'FINISHED'}
menu_id = preferences.buttons[-1].action
assert MENUS[menu_id]['items'][0]['action'] == command_id
# Preserve a user command if its optional provider later disappears.
data = buttons.extension_data(preferences)
data['commands'][0]['operator'] = 'missing_optional_addon.action'
buttons.replace_extensions(preferences, data)
assert command_id in ACTIONS and 'not registered' in resolve_operator(ACTIONS[command_id])[1]
data['commands'][0]['operator'] = 'mesh.primitive_cube_add'
buttons.replace_extensions(preferences, data)
with tempfile.TemporaryDirectory() as directory:
    target = Path(directory) / 'layout.json'
    with patch.object(buttons, '_layout_path', return_value=target):
        buttons.save_layout(preferences)
    saved = json.loads(target.read_text())
    assert saved['version'] == 4 and saved['menus'][0]['items'][0]['id'] == 'stable-item'
    assert saved['commands'][0]['id'] == command_id
    with patch.object(buttons, '_layout_path', return_value=target):
        addon_utils.disable('blender_toolbar', default_set=True)
        addon_utils.enable('blender_toolbar', default_set=True)
        preferences = buttons.get_preferences(context)
        buttons.initialize(preferences)
    assert buttons.layout_snapshot(preferences) == saved
    assert preferences.buttons[-1].action == menu_id and command_id in ACTIONS

material = bpy.data.materials.new('ToolbarTestUsedMaterial')
material.use_nodes = True
unused = bpy.data.materials.new('ToolbarTestUnusedMaterial')
obj = context.active_object
obj.data.materials.append(material)
obj.data.materials.append(material)
selection = tuple(o.as_pointer() for o in context.selected_objects)
used = dict(scene_materials(context.scene))
assert used[material] == 1 and unused not in used
assert dict(scene_materials(context.scene, True))[unused] == 0
assert selection == tuple(o.as_pointer() for o in context.selected_objects)
addon_utils.disable('blender_toolbar', default_set=True)
print('CUSTOMIZATION_RUNTIME_PASSED', bpy.app.version_string)
