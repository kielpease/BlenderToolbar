"""Portable custom operators, menu validation, migrations and rejection contracts."""

from copy import deepcopy
import unittest

from blender_toolbar.core.layout import validate_layout

BASE = {'ADD_CUBE'}
ICONS = {'AUTO', 'CUBE'}


def candidate():
    return {'version': 4, 'button_height': 24, 'font_size': 11, 'button_color': [0.2] * 3,
            'commands': [{'id': 'CUSTOM_cube', 'label': 'Small Cube', 'operator': 'mesh.primitive_cube_add',
                          'execution': 'EXEC_DEFAULT', 'context': 'VIEW_3D', 'icon': 'CUBE',
                          'properties': {'size': 0.5, 'location': [1, 2, 3]}}],
            'menus': [{'id': 'CUSTOM_menu', 'label': 'Model', 'items': [
                {'id': 'item', 'kind': 'COMMAND', 'action': 'CUSTOM_cube'}]}],
            'buttons': [{'button_id': 'button', 'label': 'Tools', 'action': 'CUSTOM_menu',
                         'icon': 'AUTO', 'kind': 'BUTTON', 'popup': False}]}


class CustomLayoutTests(unittest.TestCase):
    def test_roundtrip_and_no_input_mutation(self):
        data = candidate()
        snapshot = deepcopy(data)
        self.assertEqual(validate_layout(data, BASE, ICONS), snapshot)
        self.assertEqual(data, snapshot)

    def test_v3_preserves_every_button_field(self):
        data = candidate()
        data['version'] = 3
        data.pop('commands')
        data.pop('menus')
        data['buttons'][0]['action'] = 'ADD_CUBE'
        result = validate_layout(data, BASE, ICONS)
        self.assertEqual(result['buttons'], data['buttons'])
        self.assertEqual(result['commands'], [])
        self.assertEqual(result['menus'], [])

    def test_unknown_reference_and_menu_cycle_rejected(self):
        for item in ({'id': 'item', 'kind': 'COMMAND', 'action': 'missing'},
                     {'id': 'item', 'kind': [], 'action': 'CUSTOM_cube'},
                     {'id': 'item', 'kind': 'COMMAND', 'action': []},
                     {'id': 'item', 'kind': 'SUBMENU', 'menu': 'CUSTOM_menu'}):
            data = candidate()
            data['menus'][0]['items'] = [item]
            with self.assertRaises(ValueError):
                validate_layout(data, BASE, ICONS)

    def test_python_and_nonfinite_properties_rejected(self):
        for operator, props in (('script.python_file_run', {}), ('text.run_script', {}),
                                ('wm.context_set_value', {'value': '__import__("os")'}),
                                ('mesh.primitive_cube_add', {'size': float('nan')}),
                                ('mesh.primitive_cube_add', {'size': 10 ** 1000})):
            data = candidate()
            data['commands'][0].update(operator=operator, properties=props)
            with self.assertRaises(ValueError):
                validate_layout(data, BASE, ICONS)

    def test_depth_and_duplicate_ids_rejected(self):
        data = candidate()
        data['commands'].append(deepcopy(data['commands'][0]))
        with self.assertRaises(ValueError):
            validate_layout(data, BASE, ICONS)
        data = candidate()
        data['menus'] = [{'id': f'CUSTOM_menu{index}', 'label': str(index), 'items': [
            {'id': 'item', 'kind': 'SUBMENU', 'menu': f'CUSTOM_menu{index + 1}'}] if index < 8 else []}
                         for index in range(9)]
        data['buttons'][0]['action'] = 'CUSTOM_menu0'
        with self.assertRaises(ValueError):
            validate_layout(data, BASE, ICONS)
        data = candidate()
        data['menus'][0]['items'] *= 2
        with self.assertRaises(ValueError):
            validate_layout(data, BASE, ICONS)
