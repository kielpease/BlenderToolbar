"""Read the explicitly shared startup file and validate saved configuration hashes."""

import hashlib
import json
from pathlib import Path
import sys

import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
snapshot = json.loads((ROOT / 'config/snapshot.json').read_text(encoding='utf-8'))
for entry in snapshot['files']:
    path = ROOT / 'config' / entry['path']
    assert path.is_file()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == entry['sha256']
    assert path.stat().st_size == entry['bytes']
bpy.context.preferences.use_preferences_save = False
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'config/startup/startup.blend'), use_scripts=False)
assert len(bpy.data.scenes) and len(bpy.data.workspaces)
startup = {'scenes': len(bpy.data.scenes), 'objects': len(bpy.data.objects),
           'workspaces': len(bpy.data.workspaces),
           'unpacked_file_images': sum(bool(image.filepath) and image.packed_file is None
                                       for image in bpy.data.images if image.source == 'FILE')}
assert addon_utils.enable('blender_toolbar', default_set=True)
from blender_toolbar.core.layout import validate_layout
from blender_toolbar.actions.mesh_actions import BASE_ACTIONS
from blender_toolbar.preferences.buttons import ICON_ITEMS
layout = json.loads((ROOT / 'config/blender_toolbar/layout.json').read_text(encoding='utf-8-sig'))
validated = validate_layout(layout, set(BASE_ACTIONS), {entry[0] for entry in ICON_ITEMS})
assert len(validated['buttons']) == snapshot['toolbar_entries']
addon_utils.disable('blender_toolbar', default_set=True)
report = {'passed': True, 'blender': bpy.app.version_string, 'startup': startup,
          'toolbar_entries': len(validated['buttons']), 'checks': ['SHA256 and sizes match',
          'saved startup scene/workspaces load with scripts disabled', 'saved layout validates without installed optional tools']}
(ROOT / 'dist/shared-config-verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('SHARED_CONFIG_PASSED', json.dumps(report), flush=True)
