"""Load Blender icon artwork once and own cached native previews and GPU resources."""

from array import array
from pathlib import Path

import bpy
import bpy.utils.previews
import gpu
from gpu_extras.batch import batch_for_shader

from .tool_geometry import decode_tool_geometry, rasterize_tool_geometry

# These are portable asset names, never user-controlled paths or preview IDs.
SOURCES = {
    'AREA_LIGHT': ('SVG', 'light_area'),
    'RECTANGLE': ('SVG', 'mesh_plane'),
    'CUBE': ('SVG', 'mesh_cube'),
    'SPHERE': ('TOOL', 'ops.mesh.primitive_sphere_add_gizmo'),
    'CYLINDER': ('TOOL', 'ops.mesh.primitive_cylinder_add_gizmo'),
    'PLANE': ('TOOL', 'ops.mesh.primitive_grid_add_gizmo'),
    'EXTRUDE': ('TOOL', 'ops.mesh.extrude_region_move'),
    'BEVEL': ('TOOL', 'ops.mesh.bevel'),
    'INSET': ('TOOL', 'ops.mesh.inset'),
    'SPLINE': ('TOOL', 'ops.curve.pen'),
    'MOVE': ('TOOL', 'ops.transform.translate'),
    'ROTATE': ('TOOL', 'ops.transform.rotate'),
    'SCALE': ('TOOL', 'ops.transform.resize'),
    'UNDO': ('SVG', 'loop_back'),
    'REDO': ('SVG', 'loop_forwards'),
    'RENAME': ('SVG', 'greasepencil'),
    'LOCK': ('SVG', 'locked'),
    'UNLOCK': ('SVG', 'unlocked'),
    'MATERIAL': ('SVG', 'material'),
    'RENDER': ('SVG', 'render_still'),
    'MESH': ('SVG', 'outliner_ob_mesh'),
    'VIEWPORT': ('SVG', 'view3d'),
    'SETUP': ('SVG', 'preferences'),
    'LIGHT': ('SVG', 'light'),
    'CAMERA_DATA': ('SVG', 'camera_data'),
    'OBJECT_DATA': ('SVG', 'object_data'),
    'EDITMODE_HLT': ('SVG', 'editmode_hlt'),
    'TRASH': ('SVG', 'trash'),
    'DUPLICATE': ('SVG', 'duplicate'),
    'FILE_TICK': ('SVG', 'file_tick'),
    'FILE_FOLDER': ('SVG', 'file_folder'),
    'RENDER_ANIMATION': ('SVG', 'render_animation'),
    'MODIFIER': ('SVG', 'modifier'),
    'NODE_MATERIAL': ('SVG', 'node_material'),
    'IMAGE_DATA': ('SVG', 'image_data'),
    'TEXT': ('SVG', 'text'),
    'OUTLINER_COLLECTION': ('SVG', 'outliner_collection'),
    'CURSOR': ('SVG', 'cursor'),
    'PIVOT_CURSOR': ('SVG', 'pivot_cursor'),
    'PLAY': ('SVG', 'play'),
    'PAUSE': ('SVG', 'pause'),
    'ADD': ('SVG', 'add'),
    'VIEWZOOM': ('SVG', 'viewzoom'),
}
_geometry = {}
_pixels = {}
_preview_ids = {}
_tool_pixels = {}
_previews = None
_batches = {}
_textures = {}
_shaders = {}
_errors = {}
_loaded = False


def load() -> None:
    """Preload only the fixed Blender/tool asset registry, with no GPU work at startup."""
    global _previews, _loaded
    if _loaded:
        return
    try:
        _previews = bpy.utils.previews.new()
        asset_directory = Path(__file__).parent / 'assets'
        tool_directory = Path(bpy.utils.system_resource('DATAFILES', path='icons'))
        for key, (kind, name) in SOURCES.items():
            try:
                if kind == 'TOOL':
                    path = tool_directory / f'{name}.dat'
                    geometry = decode_tool_geometry(path.read_bytes())
                    sizes = {size: rasterize_tool_geometry(geometry, size) for size in (32, 64)}
                    preview = _previews.new(key)
                    preview.icon_size = (32, 32)
                    preview.icon_pixels_float = sizes[32]
                    preview.image_size = (64, 64)
                    preview.image_pixels_float = sizes[64]
                    _preview_ids[key] = preview.icon_id
                    _geometry[key] = geometry
                    _tool_pixels[key] = sizes
                else:
                    preview = _previews.load(key, str(asset_directory / f'{name}.svg'), 'IMAGE')
                    width, height = preview.image_size
                    if width <= 0 or height <= 0 or width > 512 or height > 512:
                        raise ValueError('Blender could not rasterize this SVG icon')
                    rgba = array('f', preview.image_pixels_float)
                    if len(rgba) != width * height * 4:
                        raise ValueError('Unexpected SVG preview pixel count')
                    # UI SVGs are monochrome: preserve their antialiased alpha,
                    # and tint with the toolbar foreground for either theme.
                    for index in range(0, len(rgba), 4):
                        rgba[index:index + 3] = array('f', (1, 1, 1))
                    _pixels[key] = (width, height, rgba)
                    _preview_ids[key] = preview.icon_id
            except (OSError, RuntimeError, ValueError) as error:
                _errors[key] = str(error)
        _loaded = True
    except Exception:
        # Roll back partially acquired resources, then preserve the original error.
        unload()
        raise


def unload() -> None:
    """Drop GPU caches and release only previews and icon IDs owned by this add-on."""
    global _previews, _loaded
    _textures.clear()
    _batches.clear()
    _shaders.clear()
    _tool_pixels.clear()
    if _previews is not None:
        bpy.utils.previews.remove(_previews)
        _previews = None
    _geometry.clear()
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
    return len(_geometry), len(_pixels), len(_batches), len(_textures)


def draw(name: str, left: float, center_y: float, size: float, foreground: tuple) -> bool:
    """Draw cached Blender artwork; upload a bounded GPU cache on first use, never read disk."""
    if name not in _geometry and name not in _pixels:
        return False
    previous_blend = gpu.state.blend_get()
    try:
        gpu.state.blend_set('ALPHA')
        is_tool = name in _geometry
        light = foreground[0] < 0.5
        if is_tool:
            side = 32 if size <= 36 else 64
            width, height = side, side
            rgba = _tool_pixels[name][side]
            key = (name, light, side)
            tint = (1, 1, 1, 1)
        else:
            width, height, rgba = _pixels[name]
            key = name
            tint = foreground
        shader = _shaders.get('image')
        if shader is None:
            shader = _shaders['image'] = gpu.shader.from_builtin('IMAGE_COLOR')
        texture = _textures.get(key)
        if texture is None:
            if is_tool and light:
                rgba = array('f', rgba)
                for index in range(0, len(rgba), 4):
                    if rgba[index] == rgba[index + 1] == rgba[index + 2]:
                        value = 1 - rgba[index]
                        rgba[index:index + 3] = array('f', (value, value, value))
            texture = _textures[key] = gpu.types.GPUTexture(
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
            shader.uniform_float('color', tint)
            batch.draw(shader)
        return True
    except (RuntimeError, ValueError) as error:
        _errors[name] = str(error)
        return False
    finally:
        gpu.state.blend_set(previous_blend)
