"""Editors for reusable operator commands and ordered custom menus."""

import json
from uuid import uuid4

import bpy
from ..actions import floating

from ..actions.catalog import refresh_catalog, search_operators
from ..actions.mesh_actions import ACTIONS, MENUS, Action, resolve_operator
from ..icons import native as native_icons
from ..preferences.buttons import (
    append_button, extension_data, get_preferences, icon_items,
    initialize, replace_extensions, MAX_BUTTONS,
)


def _add_reference(preferences, identifier, label):
    if len(preferences.buttons) < MAX_BUTTONS:
        append_button(preferences)
        button = preferences.buttons[-1]
        button.action, button.label, button.icon = identifier, label[:32], 'AUTO'


def _operator_changed(self, context):
    preferences = get_preferences(context)
    if preferences is not None:
        preferences.command_draft_operator = self.operator_id


def _json_mode_changed(self, context):
    preferences = get_preferences(context)
    if preferences is None:
        return
    try:
        if self.use_json:
            self.parameters_json = json.dumps({p.key: json.loads(p.value) for p in preferences.command_draft_parameters})
        else:
            values = json.loads(self.parameters_json)
            if type(values) is not dict:
                raise ValueError('Parameters must be a JSON object')
            preferences.command_draft_parameters.clear()
            for key, value in values.items():
                item = preferences.command_draft_parameters.add()
                item.key, item.value = key, json.dumps(value)
        self.parameter_error = ''
    except ValueError as error:
        self.parameter_error = f'Parameter edits were not copied: {error}'


class BLENDERTOOLBAR_OT_command_parameters(bpy.types.Operator):
    bl_idname = 'blender_toolbar.command_parameters'
    bl_label = 'Edit Command Parameters'
    bl_options = {'INTERNAL'}
    remove: bpy.props.IntProperty(default=-1)

    def execute(self, context):
        parameters = get_preferences(context).command_draft_parameters
        if self.remove >= 0:
            if self.remove < len(parameters):
                parameters.remove(self.remove)
        elif len(parameters) < 128:
            parameters.add()
        if context.area is not None:
            context.area.tag_redraw()
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_custom_command(bpy.types.Operator):
    """Create or edit a reusable registered-operator command."""

    bl_idname = 'blender_toolbar.custom_command'
    bl_label = 'Custom Blender Action'
    identifier: bpy.props.StringProperty(options={'HIDDEN'})
    name: bpy.props.StringProperty(name='Action Name', default='My Action', maxlen=64)
    operator_id: bpy.props.StringProperty(name='Blender Operator', search=search_operators,
                                         default='mesh.primitive_cube_add', maxlen=128, update=_operator_changed)
    execution: bpy.props.EnumProperty(name='Run', items=(('INVOKE_DEFAULT', 'Invoke / Interactive', ''),
                                                       ('EXEC_DEFAULT', 'Execute Immediately', '')),
                                       default='INVOKE_DEFAULT')
    target: bpy.props.EnumProperty(name='Context', items=(('VIEW_3D', 'Last Interacted 3D Viewport', ''),
                                                        ('CURRENT_EDITOR', 'Current Editor', '')),
                                    default='VIEW_3D')
    icon: bpy.props.EnumProperty(name='Icon', items=icon_items, default=2)
    parameters_json: bpy.props.StringProperty(name='Parameters (JSON)', default='{}', maxlen=65536)
    undo_step: bpy.props.BoolProperty(name='Record Undo for Immediate Data Edit', default=False)
    use_json: bpy.props.BoolProperty(name='Advanced: Edit Parameter JSON', default=False, update=_json_mode_changed)
    dialog_edit: bpy.props.BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    parameter_error: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        preferences = get_preferences(context)
        initialize(preferences)
        refresh_catalog()
        if self.identifier:
            entry = next((c for c in extension_data(preferences)['commands'] if c['id'] == self.identifier), None)
            if entry is None:
                return {'CANCELLED'}
            self.name, self.operator_id = entry['label'], entry['operator']
            self.execution, self.target, self.icon = entry['execution'], entry['context'], entry['icon']
            self.parameters_json = json.dumps(entry['properties'])
            self.undo_step = entry.get('undo_step', False)
        self.dialog_edit = True
        preferences.command_draft_operator = self.operator_id
        preferences.command_draft_parameters.clear()
        for key, value in json.loads(self.parameters_json).items():
            parameter = preferences.command_draft_parameters.add()
            parameter.key, parameter.value = key, json.dumps(value)
        return floating.show(self, context, width=640, confirm_text='Apply Action')

    def draw(self, context):
        layout = self.layout
        layout.prop(self.properties, 'name')
        layout.prop(self.properties, 'operator_id')
        layout.prop(self.properties, 'execution')
        layout.prop(self.properties, 'target')
        layout.prop(self.properties, 'icon')
        layout.separator()
        layout.prop(self.properties, 'use_json')
        if self.parameter_error:
            layout.label(text=self.parameter_error, icon='ERROR')
        if self.use_json:
            layout.prop(self.properties, 'parameters_json')
        else:
            layout.operator_context = 'EXEC_DEFAULT'
            layout.label(text='Parameter (search by name)                 Value (JSON)')
            for index, parameter in enumerate(get_preferences(context).command_draft_parameters):
                row = layout.row()
                row.prop(parameter, 'key', text='')
                row.prop(parameter, 'value', text='')
                row.operator('blender_toolbar.command_parameters', text='', icon='X').remove = index
            layout.operator('blender_toolbar.command_parameters', text='Add Parameter', icon='ADD')
        layout.label(text='Values: 2.0, true, "enum name", or [0, 0, 0]. Omit unchanged defaults.')
        row = layout.row()
        row.enabled = self.execution == 'EXEC_DEFAULT'
        row.prop(self.properties, 'undo_step')
        layout.label(text='Search by action name or operator ID. No pasted Python scripts.')
        layout.label(text='Apply edits here, then Save Toolbar in Setup to keep them.')

    def execute(self, context):
        preferences = get_preferences(context)
        data = extension_data(preferences)
        identifier = self.identifier or 'CUSTOM_' + uuid4().hex
        try:
            if self.dialog_edit and not self.use_json:
                parameters = preferences.command_draft_parameters
                if any(not p.key.strip() for p in parameters):
                    raise ValueError('Give each parameter a name or remove the empty row')
                if len({p.key for p in parameters}) != len(parameters):
                    raise ValueError('Duplicate parameter names')
                props = {p.key: json.loads(p.value) for p in parameters}
            else:
                props = json.loads(self.parameters_json)
            if type(props) is not dict:
                raise ValueError('Parameters must be a JSON object')
            if self.icon in {'AUTO', 'NONE'}:
                raise ValueError('Choose a concrete action icon')
            if self.undo_step and self.execution != 'EXEC_DEFAULT':
                raise ValueError('Explicit undo recording is only for immediate synchronous edits')
            command = {'id': identifier, 'label': self.name, 'operator': self.operator_id,
                       'execution': self.execution, 'context': self.target, 'icon': self.icon,
                       'properties': props, 'undo_step': self.undo_step}
            entry = Action(0, self.name, '', self.operator_id, properties=props)
            _, error = resolve_operator(entry)
            if error:
                raise ValueError(error)
            data['commands'] = [c for c in data['commands'] if c['id'] != identifier] + [command]
            replace_extensions(preferences, data)
            if not self.identifier:
                _add_reference(preferences, identifier, self.name)
        except (ValueError, TypeError) as error:
            self.parameter_error = str(error)
            if context.area is not None:
                context.area.tag_redraw()
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        floating.cancel_window(self, context)
        if context.area is not None:
            context.area.tag_redraw()
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_edit_menu_items(bpy.types.Operator):
    bl_idname = 'blender_toolbar.edit_menu_items'
    bl_label = 'Edit Custom Menu Items'
    bl_options = {'INTERNAL'}
    operation: bpy.props.EnumProperty(items=(('ADD', 'Add', ''), ('REMOVE', 'Remove', ''),
                                            ('UP', 'Up', ''), ('DOWN', 'Down', '')))
    index: bpy.props.IntProperty(default=-1)

    def execute(self, context):
        items = get_preferences(context).menu_draft_items
        if self.operation == 'ADD':
            if len(items) >= 64:
                return {'CANCELLED'}
            items.add().item_id = uuid4().hex
        elif 0 <= self.index < len(items):
            if self.operation == 'REMOVE':
                items.remove(self.index)
            else:
                target = self.index + (-1 if self.operation == 'UP' else 1)
                if 0 <= target < len(items):
                    items.move(self.index, target)
        if context.area is not None:
            context.area.tag_redraw()
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_custom_menu_editor(bpy.types.Operator):
    bl_idname = 'blender_toolbar.custom_menu_editor'
    bl_label = 'Custom Menu Designer'
    identifier: bpy.props.StringProperty(options={'HIDDEN'})

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        preferences = get_preferences(context)
        initialize(preferences)
        menu = MENUS.get(self.identifier, {'label': 'My Menu', 'items': []})
        preferences.menu_draft_id = self.identifier
        preferences.menu_draft_label = menu['label']
        preferences.menu_draft_items.clear()
        for item in menu['items']:
            draft = preferences.menu_draft_items.add()
            draft.item_id, draft.kind, draft.label = item['id'], item['kind'], item.get('label', '')
            if draft.kind != 'SEPARATOR':
                draft.reference = item.get('action', item.get('menu', 'ADD_CUBE'))
        return floating.show(self, context, width=760, confirm_text='Apply Menu')

    def draw(self, context):
        preferences = get_preferences(context)
        layout = self.layout
        layout.prop(preferences, 'menu_draft_label')
        layout.label(text='Type                         Label override                       Command / submenu')
        for index, item in enumerate(preferences.menu_draft_items):
            row = layout.row(align=False)
            row.prop(item, 'kind', text='')
            row.prop(item, 'label', text='')
            cell = row.row()
            cell.enabled = item.kind != 'SEPARATOR'
            cell.prop(item, 'reference', text='')
            for op, icon in (('UP', 'TRIA_UP'), ('DOWN', 'TRIA_DOWN'), ('REMOVE', 'X')):
                control = row.operator('blender_toolbar.edit_menu_items', text='', icon=icon)
                control.operation, control.index = op, index
        layout.operator('blender_toolbar.edit_menu_items', text='Add Menu Item', icon='ADD').operation = 'ADD'
        layout.label(text='For Submenu, choose an existing custom menu. Cycles are rejected.')
        layout.label(text='Apply edits here, then Save Toolbar in Setup to keep them.')

    @floating.close_on_finish
    def execute(self, context):
        preferences = get_preferences(context)
        data = extension_data(preferences)
        identifier = self.identifier or 'CUSTOM_' + uuid4().hex
        items = []
        for draft in preferences.menu_draft_items:
            item = {'id': draft.item_id, 'kind': draft.kind, 'label': draft.label}
            if draft.kind == 'COMMAND':
                item['action'] = draft.reference
            elif draft.kind == 'SUBMENU':
                item['menu'] = draft.reference
            items.append(item)
        menu = {'id': identifier, 'label': preferences.menu_draft_label, 'items': items}
        data['menus'] = [m for m in data['menus'] if m['id'] != identifier] + [menu]
        try:
            replace_extensions(preferences, data)
            if not self.identifier:
                _add_reference(preferences, identifier, menu['label'])
        except ValueError as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        if context.area is not None:
            context.area.tag_redraw()
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_remove_custom(bpy.types.Operator):
    bl_idname = 'blender_toolbar.remove_custom'
    bl_label = 'Remove Custom Definition'
    identifier: bpy.props.StringProperty()

    def execute(self, context):
        preferences = get_preferences(context)
        data = extension_data(preferences)
        for key in ('commands', 'menus'):
            data[key] = [entry for entry in data[key] if entry['id'] != self.identifier]
        try:
            replace_extensions(preferences, data)
        except ValueError:
            self.report({'ERROR'}, 'Remove references from toolbar buttons and menus before deleting this definition')
            return {'CANCELLED'}
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_manage_custom(bpy.types.Operator):
    bl_idname = 'blender_toolbar.manage_custom'
    bl_label = 'Custom Actions and Menus'

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        initialize(get_preferences(context))
        return floating.show(self, context, width=600)

    def draw(self, context):
        data = extension_data(get_preferences(context))
        for key, operator in (('commands', 'blender_toolbar.custom_command'),
                              ('menus', 'blender_toolbar.custom_menu_editor')):
            self.layout.label(text=key.title())
            if not data[key]:
                self.layout.label(text='None yet')
            for entry in data[key]:
                row = self.layout.row()
                row.operator_context = 'INVOKE_DEFAULT'
                row.label(text=entry['label'])
                row.operator(operator, text='Edit').identifier = entry['id']
                row.operator('blender_toolbar.remove_custom', text='', icon='X').identifier = entry['id']

    @floating.close_on_finish
    def execute(self, context):
        return {'FINISHED'}


class BLENDERTOOLBAR_OT_custom_menu(bpy.types.Operator):
    """Display named menu items without executing a command on dismissal."""
    bl_idname = 'blender_toolbar.custom_menu'
    bl_label = 'Custom Toolbar Menu'
    bl_options = {'INTERNAL'}
    menu_id: bpy.props.StringProperty()
    viewport_id: bpy.props.StringProperty()

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        if self.menu_id not in MENUS:
            return {'CANCELLED'}
        return floating.show(self, context, width=340, confirm_text='Close')

    def draw(self, context):
        menu = MENUS.get(self.menu_id)
        if menu is None:
            self.layout.label(text='This menu is no longer available', icon='ERROR')
            return
        self.layout.label(text=menu['label'])
        self.layout.separator()
        if not menu['items']:
            self.layout.label(text='Add items in Setup > Manage Custom > Edit')
        for item in menu['items']:
            if item['kind'] == 'SEPARATOR':
                self.layout.separator()
                if item.get('label'):
                    self.layout.label(text=item['label'])
            else:
                action = item.get('action', item.get('menu'))
                entry = ACTIONS.get(action)
                row = self.layout.row()
                row.enabled = entry is not None
                artwork = native_icons.icon_value(entry.icon) if entry is not None else 0
                icon = ({'icon': 'TRIA_RIGHT'} if item['kind'] == 'SUBMENU' else
                        {'icon_value': artwork} if artwork else {'icon': 'PLAY'})
                command = row.operator('blender_toolbar.run_popup_action',
                                       text=item.get('label') or (entry.label if entry else 'Unavailable'),
                                       **icon)
                command.action, command.viewport_id = action, self.viewport_id

    @floating.close_on_finish
    def execute(self, context):
        return {'FINISHED'}


CLASSES = (BLENDERTOOLBAR_OT_command_parameters, BLENDERTOOLBAR_OT_custom_command, BLENDERTOOLBAR_OT_edit_menu_items,
           BLENDERTOOLBAR_OT_custom_menu_editor, BLENDERTOOLBAR_OT_remove_custom,
           BLENDERTOOLBAR_OT_manage_custom, BLENDERTOOLBAR_OT_custom_menu)
