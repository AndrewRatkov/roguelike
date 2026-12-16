"""Координаты на карте и направления движения."""

from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True, slots=True)
class Position:
    """Клетка карты. Ось ``x`` направлена вправо, ``y`` — вниз.

    Attributes:
        x: Номер столбца.
        y: Номер строки.
    """

    x: int
    y: int

    def shifted(self, direction: "Direction") -> "Position":
        """Возвращает соседнюю клетку в заданном направлении."""
        return Position(self.x + direction.dx, self.y + direction.dy)

    def manhattan(self, other: "Position") -> int:
        """Расстояние в шагах по четырём направлениям без учёта препятствий."""
        return abs(self.x - other.x) + abs(self.y - other.y)

    def neighbors(self) -> list["Position"]:
        """Четыре соседние клетки в порядке перечисления ``Direction``."""
        return [self.shifted(direction) for direction in Direction]


class Direction(Enum):
    """Направление движения на одну клетку."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    @property
    def dx(self) -> int:
        """Смещение по горизонтали."""
        return self.value[0]

    @property
    def dy(self) -> int:
        """Смещение по вертикали."""
        return self.value[1]
