"""Видимая область."""

from roguelike.domain.game_map import GameMap
from roguelike.domain.geometry import Position


def visible_cells(game_map: GameMap, origin: Position, radius: int) -> set[Position]:
    """Клетки в круге радиуса ``radius``, к которым есть прямая видимость от ``origin``.

    Стены видны, но закрывают то, что за ними.
    """
    cells = set()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy > radius * radius:
                continue
            pos = Position(origin.x + dx, origin.y + dy)
            if game_map.in_bounds(pos) and game_map.has_line_of_sight(origin, pos):
                cells.add(pos)
    return cells
