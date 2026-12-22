"""Store the user's ordered toolbar buttons in Blender preferences."""

from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
import json

import bpy

from ..actions.mesh_actions import ACTIONS, action_items
from ..storage.layout import read_layout, write_layout
from ..icons import native as native_icons
from ..core.layout import BUTTON_FIELDS, FOCUS_KEYS, MAX_BUTTONS, SCHEMA_VERSION, validate_layout
from ..actions.mesh_actions import BASE_ACTIONS, configure_custom
from ..actions.viewport_focus import update_shortcut
from ..integrations.updates import preference_changed as update_check_preference_changed


_PACKAGE = __package__.rsplit(".", 1)[0]
ICON_ITEMS = (
    ("AUTO", "Match Action", "Show the icon for the selected action", 0),
    ("NONE", "None", "Show the label only", 1),
    ("CUBE", "Cube", "Show a cube icon", 2),
    ("EXTRUDE", "Extrude", "Show an upward arrow", 3),
    ("SPLINE", "Spline", "Show the curve drawing icon", 4),
    ("MESH", "Mesh", "Show a mesh icon", 5),
    ("MATERIAL", "Material", "Show a material icon", 6),
    ("RENDER", "Render", "Teapot", 7),
    ("UNDO", "Undo", "Undo arrow", 8),
    ("REDO", "Redo", "Redo arrow", 9),
    ("MOVE", "Translate", "Move arrows", 10),
    ("ROTATE", "Rotate", "Rotation arrow", 11),
    ("SCALE", "Scale", "Scale arrow", 12),
    ("RENAME", "Rename", "Name tag", 13),
    ("LOCK", "Lock", "Closed padlock", 14),
    ("UNLOCK", "Unlock", "Open padlock", 15),
    ("SPHERE", "Sphere", "Sphere outline", 16),
    ("CYLINDER", "Cylinder", "Cylinder outline", 17),
    ("PLANE", "Plane", "Plane outline", 18),
    ("BEVEL", "Bevel", "Blender bevel tool icon", 19),
    ("INSET", "Inset", "Blender inset tool icon", 20),
    ("VIEWPORT", "Viewport", "Blender viewport icon", 21),
    ("LIGHT", "Light", "Blender light icon", 22),
    ("CAMERA_DATA", "Camera Data", "Blender camera data icon", 23),
    ("OBJECT_DATA", "Object Data", "Blender object data icon", 24),
    ("EDITMODE_HLT", "Edit Mode", "Edit Mode toggle", 25),
    ("TRASH", "Trash", "Blender trash icon", 26),
    ("DUPLICATE", "Duplicate", "Blender duplicate icon", 27),
    ("FILE_TICK", "Save Confirmed", "Save icon with a checkmark", 28),
    ("FILE_FOLDER", "Folder", "Folder outline", 29),
    ("RENDER_ANIMATION", "Render Animation", "Blender render animation icon", 30),
    ("MODIFIER", "Modifier", "Blender modifier icon", 31),
    ("NODE_MATERIAL", "Node Material", "Blender node material icon", 32),
    ("IMAGE_DATA", "Image", "Picture outline", 33),
    ("TEXT", "Text", "Blender text icon", 34),
    ("OUTLINER_COLLECTION", "Outliner Collection", "Blender outliner collection icon", 35),
    ("CURSOR", "Cursor", "Blender cursor icon", 36),
    ("PIVOT_CURSOR", "Pivot Cursor", "Blender pivot cursor icon", 37),
    ("PLAY", "Play", "Blender play icon", 38),
    ("PAUSE", "Pause", "Blender pause icon", 39),
    ("ADD", "Add", "Blender add icon", 40),
    ("VIEWZOOM", "Zoom", "Magnifying glass", 41),
    ("AREA_LIGHT", "Area Light", "Rectangular Area Light", 42),
    ("RECTANGLE", "Rectangle", "Rectangle curve", 43),
    ("RENDER_SETTINGS", "Render Settings", "Teapot with a gear", 44),
    ("PREFERENCES", "Preferences", "Gear", 45),
    ("LINK", "Link", "Connected chain", 46),
    ("UNLINK", "Unlink", "Slashed chain", 47),
    ("BOOLEAN", "Boolean", "Overlapping shapes", 48),
    ("SAVE", "Save", "Floppy disk", 49),
    ("JOIN", "Join Objects", "Two objects joining", 50),
    ("SEPARATE", "Separate", "One object splitting", 51),
    ("GRID", "Grid", "Grid overlay", 52),
    ("SNAP", "Snap", "Magnet", 53),
    ("MIRROR", "Mirror", "Mirrored shapes", 54),
    ("FACE_SELECT", "Face Select", "Highlighted face", 55),
    ("EDGE_SELECT", "Edge Select", "Highlighted edge", 56),
    ("VERTEX_SELECT", "Vertex Select", "Highlighted vertices", 57),
    ("ISOLATE", "Isolate", "Cube inside focus brackets", 58),
    ("CONE", "Cone", "Cone outline", 59),
    ("TUBE", "Tube", "Hollow tube outline", 60),
    ("RENDERVIEW", "RenderView Frame Buffer", "Teapot in a frame with an opening arrow", 61),
)
ICON_ITEMS = ICON_ITEMS[:2] + tuple(sorted(ICON_ITEMS[2:], key=lambda item: item[1].casefold()))
_SETTINGS = (
    "button_height", "font_size", "button_color", "button_radius",
    "button_highlight_color", "custom_icon_color", "icon_color", "popup_host",
)
_saved = None
_restored = False
_load_error = None


_icon_items_cache = ()


def icon_items(_self, _context):
    """Show Blender-native previews in the chooser while retaining stable enum numbers."""
    global _icon_items_cache
    # Preserve tuple/string lifetime for Blender's dynamic enum contract.
    _icon_items_cache = tuple((key, label, description, native_icons.icon_value(key), number)
                              for key, label, description, number in ICON_ITEMS)
    return _icon_items_cache


class BLENDERTOOLBAR_PG_button(bpy.types.PropertyGroup):
    button_id: bpy.props.StringProperty()
    kind: bpy.props.EnumProperty(items=(('BUTTON', 'Button', ''), ('SEPARATOR', 'Separator', 'Optional group label')), default='BUTTON')
    label: bpy.props.StringProperty(name="Label", description="Leave blank for an icon-only button", maxlen=32)
    action: bpy.props.EnumProperty(name="Action", items=action_items, default=0)
    icon: bpy.props.EnumProperty(name="Icon", items=icon_items, default=0)
    popup: bpy.props.BoolProperty(name="Popup", description="Open a command popup before running; editor actions always open a floating window", default=False)


class BLENDERTOOLBAR_PG_menu_item(bpy.types.PropertyGroup):
    item_id: bpy.props.StringProperty()
    kind: bpy.props.EnumProperty(items=(('COMMAND', 'Command', ''), ('SUBMENU', 'Submenu', ''),
                                         ('SEPARATOR', 'Separator', '')), default='COMMAND')
    label: bpy.props.StringProperty(name='Label', maxlen=64)
    reference: bpy.props.EnumProperty(items=action_items, default=0)


def _parameter_search(_self, context, text):
    from ..actions.catalog import search_parameters
    preferences = get_preferences(context)
    return search_parameters(preferences.command_draft_operator, text) if preferences else []


class BLENDERTOOLBAR_PG_command_parameter(bpy.types.PropertyGroup):
    key: bpy.props.StringProperty(name='Parameter', search=_parameter_search, maxlen=128)
    value: bpy.props.StringProperty(name='Value (JSON)', default='0', maxlen=8192)


class BLENDERTOOLBAR_AP_preferences(bpy.types.AddonPreferences):
    bl_idname = _PACKAGE

    buttons: bpy.props.CollectionProperty(type=BLENDERTOOLBAR_PG_button)
    initialized: bpy.props.BoolProperty()
    reorder_button_id: bpy.props.StringProperty(options={'SKIP_SAVE'})
    custom_data: bpy.props.StringProperty(default='{"commands":[],"menus":[]}', options={'HIDDEN'})
    button_radius: bpy.props.IntProperty(name='Corner Radius', default=0, min=0, max=24, subtype='PIXEL')
    button_highlight_color: bpy.props.FloatVectorProperty(
        name='Button Highlight', subtype='COLOR_GAMMA', size=3,
        min=0, max=1, default=(0.432, 0.432, 0.432))
    custom_icon_color: bpy.props.BoolProperty(name='Use Custom Icon Color', default=False)
    popup_host: bpy.props.EnumProperty(name='Floating Window Layout', items=(
        ('PROPERTIES', 'Full Width', 'Use most of the window with native Properties panels below'),
        ('SIDEBAR', 'Clean Sidebar', 'Use a scrollable sidebar with no Output panels; drag its divider to widen it'),
    ), default='PROPERTIES')
    icon_color: bpy.props.FloatVectorProperty(
        name='Icon Color', subtype='COLOR_GAMMA', size=3,
        min=0, max=1, default=(0.95, 0.95, 0.95))
    auto_setup_workspace: bpy.props.BoolProperty(name='Set Up Top Toolbar on Enable', default=True)
    startup_update_checks: bpy.props.BoolProperty(
        name='Check stable add-on updates at startup', default=False,
        description='Read the published BlenderStudioSetup catalog after startup; downloads and installation remain manual',
        update=update_check_preference_changed)
    viewport_focus_spacebar: bpy.props.BoolProperty(
        name='Viewport Focus Shortcut', default=True, update=update_shortcut,
        description='Toggle viewport focus while the pointer is over a 3D Viewport')
    viewport_focus_key: bpy.props.EnumProperty(
        name='Focus Key', default='SPACE', update=update_shortcut,
        items=tuple((key, {'SPACE': 'Spacebar', 'TAB': 'Tab', 'ACCENT_GRAVE': 'Backtick'}.get(key, key), '')
                    for key in FOCUS_KEYS))
    menu_draft_id: bpy.props.StringProperty()
    menu_draft_label: bpy.props.StringProperty(name='Menu Name', maxlen=64)
    menu_draft_items: bpy.props.CollectionProperty(type=BLENDERTOOLBAR_PG_menu_item)
    command_draft_operator: bpy.props.StringProperty()
    command_draft_parameters: bpy.props.CollectionProperty(type=BLENDERTOOLBAR_PG_command_parameter)
    button_height: bpy.props.IntProperty(name="Button Height", default=24, min=16, max=64)
    font_size: bpy.props.IntProperty(name="Font Size", default=11, min=8, max=24)
    button_color: bpy.props.FloatVectorProperty(
        name="Button Background", subtype="COLOR_GAMMA", size=3,
        min=0.0, max=1.0, default=(0.29, 0.29, 0.29),
    )

    def draw(self, context):
        self.layout.prop(self, 'auto_setup_workspace')
        self.layout.prop(self, 'viewport_focus_spacebar')
        row = self.layout.row()
        row.enabled = self.viewport_focus_spacebar
        row.prop(self, 'viewport_focus_key')
        self.layout.operator('blender_toolbar.setup_workspace')
        self.layout.label(text="Configure buttons in the toolbar's BlenderToolbar Setup dialog.")
        self.layout.label(text="Use Add Custom Action and New Menu in Setup to extend the toolbar.")
        self.layout.separator()
        self.layout.prop(self, 'startup_update_checks')
        from ..ui.updates import draw_updates
        draw_updates(self.layout, context)


CLASSES = (BLENDERTOOLBAR_PG_button, BLENDERTOOLBAR_PG_menu_item,
           BLENDERTOOLBAR_PG_command_parameter, BLENDERTOOLBAR_AP_preferences)


def get_preferences(context):
    """Look up the active add-on's preferences."""
    addon = context.preferences.addons.get(_PACKAGE)
    return addon.preferences if addon else None


def configured_buttons(context):
    """Read the configured labels and actions, with one button for a fresh installation."""
    preferences = current_layout(context)
    if preferences is None or not preferences.initialized:
        return (("", "ADD_CUBE", "CUBE", False, "BUTTON"),)
    entries = []
    for button in preferences.buttons:
        label = button.label.strip()
        action = button.action
        icon = button.icon
        if icon == "AUTO" or (icon == "NONE" and not label):
            icon = ACTIONS[action].icon
        entries.append((label, action, icon, button.popup, button.kind))
    return tuple(entries)


def append_button(preferences):
    """Append a button with a stable identity."""
    button = preferences.buttons.add()
    button.button_id = uuid4().hex


def initialize(preferences):
    """Materialize the default layout when the setup dialog is first opened."""
    global _restored
    if _saved is not None and not _restored:
        _apply_layout(preferences, _saved)
    _restored = True
    if not preferences.initialized:
        append_button(preferences)
        preferences.initialized = True


def _layout_path():
    return Path(bpy.utils.user_resource("CONFIG")) / "blender_toolbar" / "layout.json"


_SHORTCUT_FIELDS = ('viewport_focus_spacebar', 'viewport_focus_key')


def _snapshot_namespace(data):
    return SimpleNamespace(
        initialized=True,
        buttons=[SimpleNamespace(**{key: button[key] for key in BUTTON_FIELDS})
                 for button in data['buttons']],
        commands=data['commands'], menus=data['menus'],
        **{key: data[key] for key in (*_SETTINGS, *_SHORTCUT_FIELDS) if key in data},
    )


def _apply_layout(preferences, saved):
    preferences.custom_data = json.dumps({'commands': saved.commands, 'menus': saved.menus})
    for key in (*_SETTINGS, *_SHORTCUT_FIELDS):
        if hasattr(saved, key):
            setattr(preferences, key, getattr(saved, key))
    preferences.buttons.clear()
    for saved_button in saved.buttons:
        button = preferences.buttons.add()
        for key, value in vars(saved_button).items():
            setattr(button, key, value)
    preferences.initialized = True


def import_layout(preferences, path):
    """Load a validated layout into Setup. Save Toolbar makes it the startup default."""
    data = read_layout(path, set(BASE_ACTIONS), {item[0] for item in ICON_ITEMS})
    if data is None:
        raise ValueError('Toolbar layout file not found')
    initialize(preferences)
    configure_custom(data['commands'], data['menus'])
    _apply_layout(preferences, _snapshot_namespace(data))
    preferences.reorder_button_id = ''


def export_layout(preferences, path):
    """Write a standalone copy of the current toolbar setup."""
    initialize(preferences)
    write_layout(path, layout_snapshot(preferences), set(BASE_ACTIONS), {item[0] for item in ICON_ITEMS})


def current_layout(context):
    """Read the cached disk layout until Setup opens for editing."""
    return _saved if _saved is not None and not _restored else get_preferences(context)


def load_saved_layout():
    """Read and validate the disk layout once per add-on registration."""
    global _saved, _restored, _load_error
    _saved = _load_error = None
    _restored = False
    configure_custom()
    try:
        data = read_layout(_layout_path(), set(BASE_ACTIONS), {item[0] for item in ICON_ITEMS})
        if data is None:
            return
        _saved = _snapshot_namespace(data)
        configure_custom(data['commands'], data['menus'])
    except (OSError, KeyError, ValueError) as error:
        _load_error = str(error)


def layout_error():
    """Return a startup read error for display in Setup."""
    return _load_error


def save_layout(preferences):
    """Save the toolbar separately from Blender's installed add-on preferences."""
    if _load_error is not None:
        raise ValueError(f"Move the unreadable layout file before saving: {_layout_path()}")
    initialize(preferences)
    data = layout_snapshot(preferences)
    write_layout(_layout_path(), data, set(BASE_ACTIONS), {item[0] for item in ICON_ITEMS})


def extension_data(preferences):
    """Adapt Blender storage to the canonical reusable command/menu model."""
    initialize(preferences)
    return json.loads(preferences.custom_data)


def layout_snapshot(preferences):
    """Build a portable candidate without writing or altering it."""
    return {
        "version": SCHEMA_VERSION,
        "button_height": preferences.button_height,
        "font_size": preferences.font_size,
        "button_color": list(preferences.button_color),
        "button_radius": preferences.button_radius,
        "button_highlight_color": list(preferences.button_highlight_color),
        "custom_icon_color": preferences.custom_icon_color,
        "icon_color": list(preferences.icon_color),
        "popup_host": preferences.popup_host,
        **{key: getattr(preferences, key) for key in _SHORTCUT_FIELDS},
        "buttons": [
            {key: getattr(button, key) for key in BUTTON_FIELDS}
            for button in preferences.buttons
        ],
        **json.loads(preferences.custom_data),
    }


def replace_extensions(preferences, extensions):
    """Validate the complete candidate before updating preferences or action lookup."""
    data = layout_snapshot(preferences)
    data.update(extensions)
    candidate = validate_layout(data, set(BASE_ACTIONS), {item[0] for item in ICON_ITEMS})
    configure_custom(candidate['commands'], candidate['menus'])
    preferences.custom_data = json.dumps({'commands': candidate['commands'], 'menus': candidate['menus']})
