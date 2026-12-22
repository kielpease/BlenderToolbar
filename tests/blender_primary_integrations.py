"""Verify active primary integrations without importing the retired add-on."""
from pathlib import Path
import importlib
import sys

import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from dev_paths import checkout

for tool, package in (('object_renamer', 'blender_object_renamer'), ('renderview', 'renderview_pro')):
    source = checkout(tool)
    sys.path.insert(0, str(source))
    module = importlib.import_module(package)
    assert Path(module.__file__).resolve().is_relative_to(source)
    module.register()

assert addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.ui import workspace
from blender_toolbar.preferences.buttons import get_preferences
from blender_toolbar.integrations.standalone_tools import registered_operator
workspace.cancel_startup_setup()
get_preferences(bpy.context).auto_setup_workspace = False

assert registered_operator('blender_toolbar.render_controls').idname() == bpy.ops.renderview_pro.open_render_settings.idname()
assert registered_operator('blender_render_controls.start_render').idname() == bpy.ops.renderview_pro.start_render_queue.idname()
assert registered_operator('blender_toolbar.rename_selected').idname() == bpy.ops.blender_object_renamer.open.idname()
assert 'blender_render_controls' not in sys.modules
addon_utils.disable('blender_toolbar', default_set=True)
importlib.import_module('renderview_pro').unregister()
importlib.import_module('blender_object_renamer').unregister()
assert registered_operator('blender_toolbar.render_controls') is None
print('PRIMARY_INTEGRATIONS_PASSED', bpy.app.version_string, bpy.app.build_hash.decode())
