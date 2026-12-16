"""Поиск пути по карте."""

from collections import deque
from collections.abc import Callable

from roguelike.domain.game_map import GameMap
from roguelike.domain.geometry import Direction, Position


def first_step(
    game_map: GameMap,
    start: Position,
    goal: Position,
    is_blocked: Callable[[Position], bool],
    max_depth: int,
) -> Direction | None:
    """Первый шаг кратчайшего пути от ``start`` к ``goal`` (поиск в ширину).

    Args:
        game_map: Карта уровня.
        start: Откуда идём.
        goal: Куда идём. Клетка цели допустима, даже если ``is_blocked`` её запрещает.
        is_blocked: Занята ли клетка (например, другим мобом).
        max_depth: Максимальная длина пути; дальше поиск не идёт.

    Returns:
        Направление первого шага или ``None``, если пути нет или он длиннее ``max_depth``.
    """
    first: dict[Position, Direction | None] = {start: None}
    queue: deque[tuple[Position, int]] = deque([(start, 0)])
    while queue:
        pos, depth = queue.popleft()
        if pos == goal:
            return first[pos]
        if depth >= max_depth:
            continue
        for direction in Direction:
            nxt = pos.shifted(direction)
            if nxt in first or not game_map.is_walkable(nxt):
                continue
            if nxt != goal and is_blocked(nxt):
                continue
            first[nxt] = first[pos] or direction
            queue.append((nxt, depth + 1))
    return None
