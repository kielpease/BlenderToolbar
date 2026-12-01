"""Plan joins for a rectangular group of viewports without importing Blender."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ViewRect:
    """An editor rectangle identified by a session-local key."""

    key: int
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def top(self) -> int:
        return self.y + self.height


def joined_rect(first: ViewRect, second: ViewRect, gap: int = 4) -> ViewRect | None:
    """Return the union only when the two editors share a complete edge."""
    horizontal = (first.y == second.y and first.height == second.height
                  and (0 <= second.x - first.right <= gap
                       or 0 <= first.x - second.right <= gap))
    vertical = (first.x == second.x and first.width == second.width
                and (0 <= second.y - first.top <= gap
                     or 0 <= first.y - second.top <= gap))
    if not (horizontal or vertical):
        return None
    x, y = min(first.x, second.x), min(first.y, second.y)
    return ViewRect(first.key, x, y, max(first.right, second.right) - x,
                    max(first.top, second.top) - y)


def plan_joins(viewports: list[ViewRect], selected: int,
               protected: list[ViewRect], gap: int = 4) -> list[tuple[int, int]]:
    """Plan full-edge joins, always keeping the selected viewport's contents.

    Reject layouts containing another editor inside the viewport block, holes,
    or a non-rectangular viewport arrangement before making any screen edits.
    Each pair is (keep, remove), matching screen.area_join's source and target.
    """
    pending = list(viewports)
    if not pending or selected not in {rect.key for rect in pending}:
        raise ValueError('Choose a 3D Viewport to expand')
    if len({rect.key for rect in pending}) != len(pending):
        raise ValueError('Viewport identities must be unique')
    bounds = (min(r.x for r in pending), min(r.y for r in pending),
              max(r.right for r in pending), max(r.top for r in pending))
    for rect in protected:
        if (max(bounds[0], rect.x) < min(bounds[2], rect.right)
                and max(bounds[1], rect.y) < min(bounds[3], rect.top)):
            raise ValueError('Another editor interrupts the viewport block')
    joins = []
    while len(pending) > 1:
        found = False
        for i, first in enumerate(pending):
            for j in range(i + 1, len(pending)):
                second = pending[j]
                keep, remove = (second, first) if second.key == selected else (first, second)
                merged = joined_rect(keep, remove, gap)
                if merged is None:
                    continue
                joins.append((keep.key, remove.key))
                pending = [r for r in pending if r.key not in {keep.key, remove.key}]
                pending.append(merged)
                found = True
                break
            if found:
                break
        if not found:
            raise ValueError('The 3D Viewports must form one rectangular, joinable block')
    return joins
