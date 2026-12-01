"""Pure validation and migration of portable toolbar layouts."""

from copy import deepcopy
from math import isfinite
import re

SCHEMA_VERSION = 4
MAX_BUTTONS = 128
BUTTON_FIELDS = ("button_id", "label", "action", "icon", "popup", "kind")
FOCUS_KEYS = ('SPACE', 'TAB', 'ACCENT_GRAVE', *(f'F{i}' for i in range(1, 13)), *'ABCDEFGHIJKLMNOPQRSTUVWXYZ')


def validate_layout(data: object, action_ids: set[str], icon_ids: set[str]) -> dict:
    """Validate a candidate without mutation; migrate v1/v2/v3 while preserving IDs and order."""
    if not isinstance(data, dict) or type(data.get('version')) is not int or data['version'] not in (1, 2, 3, 4):
        raise ValueError('Unsupported toolbar layout version')
    candidate = deepcopy(data)
    if 'popup_host' in candidate and candidate['popup_host'] not in ('PROPERTIES', 'SIDEBAR'):
        raise ValueError('Invalid floating window layout')
    if 'viewport_focus_spacebar' in candidate and type(candidate['viewport_focus_spacebar']) is not bool:
        raise ValueError('Invalid viewport focus shortcut toggle')
    if 'viewport_focus_key' in candidate and candidate['viewport_focus_key'] not in FOCUS_KEYS:
        raise ValueError('Invalid viewport focus key')
    if candidate['version'] < 4:
        candidate['commands'], candidate['menus'] = [], []
    custom_ids = validate_extensions(candidate.get('commands'), candidate.get('menus'), action_ids, icon_ids)
    action_ids = action_ids | custom_ids
    for key, minimum, maximum in (("button_height", 16, 64), ("font_size", 8, 24)):
        if type(candidate.get(key)) is not int or not minimum <= candidate[key] <= maximum:
            raise ValueError(f'Invalid {key}')
    for key in ('button_color', 'button_highlight_color', 'icon_color'):
        if key != 'button_color' and key not in candidate:
            continue
        color = candidate.get(key)
        if not isinstance(color, list) or len(color) != 3 or not all(
                type(channel) in (int, float) and 0 <= channel <= 1 for channel in color):
            raise ValueError(f'Invalid {key}')
    if 'custom_icon_color' in candidate and type(candidate['custom_icon_color']) is not bool:
        raise ValueError('Invalid custom icon color toggle')
    if 'button_radius' in candidate and (
            type(candidate['button_radius']) is not int or not 0 <= candidate['button_radius'] <= 24):
        raise ValueError('Invalid button corner radius')
    buttons = candidate.get('buttons')
    if not isinstance(buttons, list) or len(buttons) > MAX_BUTTONS:
        raise ValueError('Invalid button list')
    ids = set()
    for button in buttons:
        if not isinstance(button, dict):
            raise ValueError('Invalid button entry')
        if candidate['version'] == 1:
            button['popup'] = False
        if candidate['version'] < 3:
            button['kind'] = 'BUTTON'
        if any(not isinstance(button.get(key), str) for key in ('button_id', 'label', 'action', 'icon')):
            raise ValueError('Invalid button field')
        if (not button['button_id'] or button['button_id'] in ids or len(button['label']) > 32
                or button['action'] not in action_ids or button['icon'] not in icon_ids
                or type(button.get('popup')) is not bool
                or button.get('kind') not in ('BUTTON', 'SEPARATOR')):
            raise ValueError('Invalid button settings')
        ids.add(button['button_id'])
    candidate['version'] = SCHEMA_VERSION
    return candidate


def _json_value(value: object, depth: int = 0) -> bool:
    if depth > 6:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) in (int, float):
        return abs(value) < 1e100 and isfinite(value)
    if type(value) is str:
        return len(value) <= 4096
    if type(value) is list:
        return len(value) <= 128 and all(_json_value(v, depth + 1) for v in value)
    if type(value) is dict:
        return len(value) <= 128 and all(type(k) is str and len(k) <= 128 and _json_value(v, depth + 1)
                                        for k, v in value.items())
    return False


def operator_allowed(identifier: str) -> bool:
    """Allow operator identifiers, excluding script/console execution entry points."""
    return (len(identifier) <= 128 and bool(re.fullmatch(r'[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*', identifier))
            and identifier.split('.')[0] not in {'script', 'console', 'text'}
            and not identifier.startswith(('wm.context_', 'wm.properties_'))
            and identifier not in {'wm.python_file_run', 'wm.operator_cheat_sheet'})


def validate_extensions(commands: object, menus: object, base_actions: set[str], icons: set[str]) -> set[str]:
    """Validate reusable operators and bounded acyclic menus without Blender access."""
    if type(commands) is not list or len(commands) > 256 or type(menus) is not list or len(menus) > 64:
        raise ValueError('Invalid custom command or menu list')
    ids = set(base_actions)
    for entry in [*commands, *menus]:
        if (type(entry) is not dict or type(entry.get('id')) is not str
                or not re.fullmatch(r'CUSTOM_[a-zA-Z0-9_]{1,64}', entry['id']) or entry['id'] in ids
                or type(entry.get('label')) is not str or not 1 <= len(entry['label']) <= 64
                or not entry['label'].strip()):
            raise ValueError('Invalid or duplicate custom identifier/label')
        ids.add(entry['id'])
    for command in commands:
        if (type(command.get('operator')) is not str or not operator_allowed(command['operator'])
                or any(type(command.get(key)) is not str for key in ('execution', 'context', 'icon'))
                or command.get('execution') not in {'EXEC_DEFAULT', 'INVOKE_DEFAULT'}
                or command.get('context') not in {'VIEW_3D', 'CURRENT_EDITOR'}
                or command.get('icon') not in icons - {'AUTO', 'NONE'}
                or type(command.get('undo_step', False)) is not bool
                or (command.get('undo_step', False) and command.get('execution') != 'EXEC_DEFAULT')
                or type(command.get('properties')) is not dict or not _json_value(command['properties'])):
            raise ValueError('Invalid custom operator, context, properties or icon')
    menu_map = {menu['id']: menu for menu in menus}
    command_ids = base_actions | {command['id'] for command in commands}
    for menu in menus:
        if type(menu.get('items')) is not list or len(menu['items']) > 64:
            raise ValueError('Invalid menu item list')
        item_ids = set()
        for item in menu['items']:
            if (type(item) is not dict or type(item.get('kind')) is not str
                    or item.get('kind') not in {'COMMAND', 'SUBMENU', 'SEPARATOR'}
                    or type(item.get('id')) is not str or not item['id'] or item['id'] in item_ids
                    or type(item.get('label', '')) is not str or len(item.get('label', '')) > 64):
                raise ValueError('Invalid menu item')
            item_ids.add(item['id'])
            if item['kind'] == 'COMMAND' and (type(item.get('action')) is not str or item.get('action') not in command_ids):
                raise ValueError('Unknown menu command')
            if item['kind'] == 'SUBMENU' and (type(item.get('menu')) is not str or item.get('menu') not in menu_map):
                raise ValueError('Unknown submenu')
    visiting, depths = set(), {}
    def visit(key):
        if key in visiting:
            raise ValueError('Menu nesting is cyclic')
        if key in depths:
            return depths[key]
        visiting.add(key)
        depth = 1 + max((visit(item['menu']) for item in menu_map[key]['items']
                         if item['kind'] == 'SUBMENU'), default=0)
        visiting.remove(key)
        if depth > 8:
            raise ValueError('Menu nesting exceeds eight levels')
        depths[key] = depth
        return depth
    for key in menu_map:
        visit(key)
    return ids - base_actions
