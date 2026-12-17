"""Load bundled SVG icon artwork once and own cached native previews and GPU resources."""

from array import array
from pathlib import Path

import bpy
import bpy.utils.previews
import gpu
from gpu_extras.batch import batch_for_shader

# These are portable asset names, never user-controlled paths or preview IDs.
SOURCES = {
    'AREA_LIGHT': 'toolbar_area_light',
    'RECTANGLE': 'toolbar_rectangle',
    'CUBE': 'toolbar_cube',
    'SPHERE': 'toolbar_sphere',
    'CYLINDER': 'toolbar_cylinder',
    'CONE': 'toolbar_cone',
    'TUBE': 'toolbar_tube',
    'PLANE': 'toolbar_plane',
    'EXTRUDE': 'toolbar_extrude',
    'BEVEL': 'toolbar_bevel',
    'INSET': 'toolbar_inset',
    'SPLINE': 'toolbar_spline',
    'MOVE': 'toolbar_move',
    'ROTATE': 'toolbar_rotate',
    'SCALE': 'toolbar_scale',
    'UNDO': 'toolbar_undo',
    'REDO': 'toolbar_redo',
    'RENAME': 'toolbar_rename',
    'LOCK': 'toolbar_lock',
    'UNLOCK': 'toolbar_unlock',
    'MATERIAL': 'toolbar_material',
    'RENDER': 'toolbar_render',
    'RENDERVIEW': 'toolbar_renderview',
    'RENDER_SETTINGS': 'toolbar_render_settings',
    'PREFERENCES': 'toolbar_preferences',
    'LINK': 'toolbar_link',
    'UNLINK': 'toolbar_unlink',
    'BOOLEAN': 'toolbar_boolean',
    'MESH': 'toolbar_mesh',
    'VIEWPORT': 'toolbar_viewport',
    'SETUP': 'preferences',
    'LIGHT': 'toolbar_light',
    'CAMERA_DATA': 'toolbar_camera_data',
    'OBJECT_DATA': 'toolbar_object_data',
    'EDITMODE_HLT': 'toolbar_editmode_hlt',
    'TRASH': 'toolbar_trash',
    'DUPLICATE': 'toolbar_duplicate',
    'FILE_TICK': 'toolbar_file_tick',
    'FILE_FOLDER': 'toolbar_file_folder',
    'RENDER_ANIMATION': 'toolbar_render_animation',
    'MODIFIER': 'toolbar_modifier',
    'NODE_MATERIAL': 'toolbar_node_material',
    'IMAGE_DATA': 'toolbar_image_data',
    'TEXT': 'toolbar_text',
    'OUTLINER_COLLECTION': 'toolbar_outliner_collection',
    'CURSOR': 'toolbar_cursor',
    'PIVOT_CURSOR': 'toolbar_pivot_cursor',
    'PLAY': 'toolbar_play',
    'PAUSE': 'toolbar_pause',
    'ADD': 'toolbar_add',
    'VIEWZOOM': 'toolbar_viewzoom',
    'VERTEX_SELECT': 'toolbar_vertex_select',
    'EDGE_SELECT': 'toolbar_edge_select',
    'FACE_SELECT': 'toolbar_face_select',
    'MIRROR': 'toolbar_mirror',
    'ISOLATE': 'toolbar_isolate',
    'SNAP': 'toolbar_snap',
    'GRID': 'toolbar_grid',
    'SEPARATE': 'toolbar_separate',
    'JOIN': 'toolbar_join',
    'SAVE': 'toolbar_save',
}
_pixels = {}
_preview_ids = {}
_previews = None
_batches = {}
_textures = {}
_shaders = {}
_errors = {}
_loaded = False


def load() -> None:
    """Preload the fixed SVG asset registry, with no GPU work at startup."""
    global _previews, _loaded
    if _loaded:
        return
    try:
        _previews = bpy.utils.previews.new()
        asset_directory = Path(__file__).parent / 'assets'
        for key, name in SOURCES.items():
            try:
                _load_svg(key, asset_directory / f'{name}.svg')
            except (OSError, RuntimeError, ValueError) as error:
                _errors[key] = str(error)
        _loaded = True
    except Exception:
        # Roll back partially acquired resources, then preserve the original error.
        unload()
        raise



def _load_svg(key, path):
    preview = _previews.load(key, str(path), 'IMAGE')
    width, height = preview.image_size
    if width <= 0 or height <= 0 or width > 512 or height > 512:
        raise ValueError('Blender could not rasterize this SVG icon')
    rgba = array('f', preview.image_pixels_float)
    if len(rgba) != width * height * 4:
        raise ValueError('Unexpected SVG preview pixel count')
    # Keep the RenderView opening arrow's accent; other artwork is a tintable mask.
    # Both still receive the configured foreground tint when drawn.
    if key != 'RENDERVIEW':
        white = array('f', (1, 1, 1))
        for index in range(0, len(rgba), 4):
            rgba[index:index + 3] = white
    _pixels[key] = (width, height, rgba)
    _preview_ids[key] = preview.icon_id

def unload() -> None:
    """Drop GPU caches and release only previews and icon IDs owned by this add-on."""
    global _previews, _loaded
    _textures.clear()
    _batches.clear()
    _shaders.clear()
    if _previews is not None:
        bpy.utils.previews.remove(_previews)
        _previews = None
    _pixels.clear()
    _preview_ids.clear()
    _errors.clear()
    _loaded = False


def icon_value(name: str) -> int:
    """Return a session-local UI preview ID without ever persisting it."""
    return _preview_ids.get(name, 0)


def errors() -> dict[str, str]:
    """Return fallback explanations for the Setup UI and runtime verification."""
    return dict(_errors)


def resource_counts() -> tuple[int, int, int, int]:
    """Report owned tool icons, SVG previews, GPU batches and GPU textures."""
    return 0, len(_pixels), len(_batches), len(_textures)


def draw(name: str, left: float, center_y: float, size: float, foreground: tuple) -> bool:
    """Draw cached Blender artwork; upload a bounded GPU cache on first use, never read disk."""
    if name not in _pixels:
        return False
    previous_blend = gpu.state.blend_get()
    try:
        gpu.state.blend_set('ALPHA')
        width, height, rgba = _pixels[name]
        shader = _shaders.get('image')
        if shader is None:
            shader = _shaders['image'] = gpu.shader.from_builtin('IMAGE_COLOR')
        texture = _textures.get(name)
        if texture is None:
            texture = _textures[name] = gpu.types.GPUTexture(
                (width, height), format='RGBA16F',
                data=gpu.types.Buffer('FLOAT', len(rgba), rgba))
            texture.filter_mode(True)
        batch = _batches.get('image')
        if batch is None:
            batch = _batches['image'] = batch_for_shader(shader, 'TRI_FAN', {
                'pos': ((0, 0), (1, 0), (1, 1), (0, 1)),
                'texCoord': ((0, 0), (1, 0), (1, 1), (0, 1)),
            })
        draw_width = size * min(1.0, width / height)
        draw_height = size * min(1.0, height / width)
        with gpu.matrix.push_pop():
            gpu.matrix.translate((left + (size - draw_width) / 2, center_y - draw_height / 2, 0))
            gpu.matrix.scale((draw_width, draw_height, 1))
            shader.bind()
            shader.uniform_sampler('image', texture)
            shader.uniform_float('color', foreground)
            batch.draw(shader)
        return True
    except (RuntimeError, ValueError) as error:
        _errors[name] = str(error)
        return False
    finally:
        gpu.state.blend_set(previous_blend)
