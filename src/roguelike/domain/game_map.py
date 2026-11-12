"""Карта уровня: клетки, проходимость и прямая видимость."""

from collections.abc import Sequence
from enum import Enum

from roguelike.domain.geometry import Position


class Tile(Enum):
    """Тип клетки карты; значение — символ в текстовом представлении."""

    WALL = "#"
    FLOOR = "."
    EXIT = ">"

    @property
    def walkable(self) -> bool:
        """Можно ли встать на клетку."""
        return self is not Tile.WALL


class GameMap:
    """Прямоугольная карта клеток. Всё за её пределами считается стеной."""

    def __init__(self, tiles: Sequence[Sequence[Tile]]) -> None:
        """Создаёт карту из строк клеток.

        Raises:
            ValueError: Карта пуста или строки разной длины.
        """
        if not tiles or not tiles[0]:
            raise ValueError("карта не может быть пустой")
        width = len(tiles[0])
        if any(len(row) != width for row in tiles):
            raise ValueError("все строки карты должны быть одной длины")
        self._tiles = [list(row) for row in tiles]

    @classmethod
    def from_rows(cls, rows: Sequence[str]) -> "GameMap":
        """Создаёт карту из текстовых строк (``#`` — стена, ``.`` — пол, ``>`` — выход).

        Raises:
            ValueError: Встретился неизвестный символ.
        """
        try:
            return cls([[Tile(ch) for ch in row] for row in rows])
        except ValueError as error:
            raise ValueError(f"некорректная карта: {error}") from error

    @property
    def width(self) -> int:
        """Ширина карты в клетках."""
        return len(self._tiles[0])

    @property
    def height(self) -> int:
        """Высота карты в клетках."""
        return len(self._tiles)

    def in_bounds(self, pos: Position) -> bool:
        """Лежит ли клетка внутри карты."""
        return 0 <= pos.x < self.width and 0 <= pos.y < self.height

    def tile_at(self, pos: Position) -> Tile:
        """Клетка в позиции; за пределами карты — стена."""
        if not self.in_bounds(pos):
            return Tile.WALL
        return self._tiles[pos.y][pos.x]

    def is_walkable(self, pos: Position) -> bool:
        """Можно ли встать на клетку (без учёта существ)."""
        return self.tile_at(pos).walkable

    def has_line_of_sight(self, origin: Position, target: Position) -> bool:
        """Есть ли прямая видимость: между клетками по линии Брезенхэма нет стен."""
        return all(self.tile_at(pos).walkable for pos in _line(origin, target)[1:-1])


def _line(a: Position, b: Position) -> list[Position]:
    """Клетки отрезка от ``a`` до ``b`` включительно (алгоритм Брезенхэма)."""
    x, y = a.x, a.y
    dx, dy = abs(b.x - x), -abs(b.y - y)
    sx = 1 if x < b.x else -1
    sy = 1 if y < b.y else -1
    err = dx + dy
    cells = []
    while True:
        cells.append(Position(x, y))
        if x == b.x and y == b.y:
            return cells
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy
