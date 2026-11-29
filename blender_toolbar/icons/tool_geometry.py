"""Decode Blender's bounded VCO triangle icon resource format without Blender imports."""

from dataclasses import dataclass
from array import array
from math import ceil, floor


@dataclass(frozen=True)
class ToolGeometry:
    """Normalized triangle vertices and unpremultiplied RGBA colors."""

    positions: tuple[tuple[float, float], ...]
    colors: tuple[tuple[float, float, float, float], ...]


def decode_tool_geometry(data: bytes) -> ToolGeometry:
    """Read validated VCO geometry; reject unfamiliar or truncated asset formats."""
    if len(data) <= 8 or len(data) > 4 * 1024 * 1024 or data[:4] != b'VCO\x00':
        raise ValueError('Unsupported Blender tool icon header or size')
    if (len(data) - 8) % 18:
        raise ValueError('Truncated Blender tool icon triangles')
    width, height = data[4:6]
    if not width or not height:
        raise ValueError('Invalid Blender tool icon coordinate range')
    vertex_count = ((len(data) - 8) // 18) * 3
    color_start = 8 + vertex_count * 2
    positions = tuple((data[8 + i * 2] / width, data[9 + i * 2] / height)
                      for i in range(vertex_count))
    colors = tuple(tuple(channel / 255 for channel in data[color_start + i * 4:color_start + i * 4 + 4])
                   for i in range(vertex_count))
    return ToolGeometry(positions, colors)


def rasterize_tool_geometry(geometry: ToolGeometry, size: int, samples: int = 4) -> array:
    """Rasterize ordered colored triangles with area-averaged edge coverage.

    Tool artwork contains very thin strokes. Drawing those triangles directly at
    button resolution drops strokes; supersampling preserves their coverage.
    The returned RGBA pixels are straight-alpha floats, with the origin below.
    """
    if not 8 <= size <= 128 or not 1 <= samples <= 4:
        raise ValueError('Unsupported tool preview resolution')
    side = size * samples
    pixels = array('f', [0.0]) * (side * side * 4)
    for index in range(0, len(geometry.positions), 3):
        (ax, ay), (bx, by), (cx, cy) = (
            (x * side, y * side) for x, y in geometry.positions[index:index + 3])
        divisor = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(divisor) < 1e-10:
            continue
        colors = geometry.colors[index:index + 3]
        for y in range(max(0, floor(min(ay, by, cy))), min(side, ceil(max(ay, by, cy)))):
            py = y + 0.5
            for x in range(max(0, floor(min(ax, bx, cx))), min(side, ceil(max(ax, bx, cx)))):
                px = x + 0.5
                wa = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / divisor
                wb = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / divisor
                wc = 1 - wa - wb
                if min(wa, wb, wc) < -1e-8:
                    continue
                rgba = [sum(weight * color[channel] for weight, color in zip((wa, wb, wc), colors))
                        for channel in range(4)]
                offset = (y * side + x) * 4
                alpha = rgba[3]
                for channel in range(3):
                    pixels[offset + channel] = rgba[channel] * alpha + pixels[offset + channel] * (1 - alpha)
                pixels[offset + 3] = alpha + pixels[offset + 3] * (1 - alpha)
    result = array('f', [0.0]) * (size * size * 4)
    count = samples * samples
    for y in range(size):
        for x in range(size):
            total = [0.0] * 4
            for sy in range(samples):
                for sx in range(samples):
                    offset = ((y * samples + sy) * side + x * samples + sx) * 4
                    for channel in range(4):
                        total[channel] += pixels[offset + channel]
            offset = (y * size + x) * 4
            if total[3]:
                for channel in range(3):
                    result[offset + channel] = total[channel] / total[3]
            result[offset + 3] = total[3] / count
    return result
