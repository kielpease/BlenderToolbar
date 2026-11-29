"""Pure rectangle placement for help boxes around overlapping editor controls."""

Rect = tuple[float, float, float, float]


def free_rectangles(bounds: Rect, obstacles: tuple[Rect, ...], margin: float) -> list[Rect]:
    """Subtract padded controls from an inset editor rectangle."""
    left, bottom, right, top = bounds
    free = [(left + margin, bottom + margin, right - margin, top - margin)]
    free = [r for r in free if r[2] > r[0] and r[3] > r[1]]
    for obstacle in obstacles:
        ox1, oy1, ox2, oy2 = obstacle
        ox1, oy1, ox2, oy2 = ox1 - margin, oy1 - margin, ox2 + margin, oy2 + margin
        remaining = []
        for x1, y1, x2, y2 in free:
            ix1, iy1, ix2, iy2 = max(x1, ox1), max(y1, oy1), min(x2, ox2), min(y2, oy2)
            if ix1 >= ix2 or iy1 >= iy2:
                remaining.append((x1, y1, x2, y2))
                continue
            remaining.extend(r for r in (
                (x1, y1, ix1, y2), (ix2, y1, x2, y2),
                (ix1, y1, ix2, iy1), (ix1, iy2, ix2, y2),
            ) if r[2] > r[0] and r[3] > r[1])
        free = remaining
    return free


def place_box(free: list[Rect], width: float, height: float,
              anchor: tuple[float, float]) -> Rect | None:
    """Fit a complete box nearest its desired upper-left corner, or hide it."""
    candidates = []
    for x1, y1, x2, y2 in free:
        if x2 - x1 < width or y2 - y1 < height:
            continue
        left = max(x1, min(anchor[0], x2 - width))
        top = max(y1 + height, min(anchor[1], y2))
        candidates.append((left, top - height, left + width, top))
    return min(candidates, key=lambda r: (r[0] - anchor[0]) ** 2 + (r[3] - anchor[1]) ** 2,
               default=None)
