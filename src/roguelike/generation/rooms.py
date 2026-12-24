"""Процедурная раскладка уровня из прямоугольных комнат и коридоров."""

from dataclasses import dataclass
from random import Random

from roguelike.domain.game_map import GameMap, Tile
from roguelike.domain.geometry import Position
from roguelike.generation.layout import LevelLayout


@dataclass(frozen=True, slots=True)
class Room:
    """Прямоугольная комната (внутренняя часть, без стен)."""

    x: int
    y: int
    width: int
    height: int

    @property
    def center(self) -> Position:
        """Центральная клетка."""
        return Position(self.x + self.width // 2, self.y + self.height // 2)

    def cells(self) -> list[Position]:
        """Все клетки пола комнаты."""
        return [
            Position(x, y)
            for y in range(self.y, self.y + self.height)
            for x in range(self.x, self.x + self.width)
        ]

    def intersects(self, other: "Room", margin: int = 1) -> bool:
        """Пересекаются ли комнаты с учётом зазора ``margin`` клеток."""
        return (
            self.x - margin < other.x + other.width
            and other.x - margin < self.x + self.width
            and self.y - margin < other.y + other.height
            and other.y - margin < self.y + self.height
        )


class RoomsLayoutGenerator:
    """Случайные комнаты, соединённые Г-образными коридорами.

    Комнаты соединяются по порядку создания, поэтому уровень всегда связен.
    Игрок начинает в первой комнате, выход — в последней, руна — в одной из
    остальных. На последнем ярусе вместо выхода и руны лежит Каменная Печать.
    Мобы получают клетки во всех комнатах, кроме стартовой.
    """

    def __init__(self, width: int, height: int, max_rooms: int = 9) -> None:
        """Создаёт генератор карты ``width`` x ``height``."""
        self.width = width
        self.height = height
        self.max_rooms = max_rooms

    def generate(self, rng: Random, final: bool, mob_count: int) -> LevelLayout:
        """Создаёт раскладку с ``mob_count`` местами для мобов (роли не назначены)."""
        grid = [[Tile.WALL] * self.width for _ in range(self.height)]
        rooms = self._place_rooms(grid, rng)
        start = rooms[0].center
        taken = {start}
        layout = LevelLayout(GameMap([[Tile.WALL]]), start)
        if final:
            layout.seal = self._free_cell(rooms[-1:], taken, rng)
        else:
            exit_pos = rooms[-1].center
            grid[exit_pos.y][exit_pos.x] = Tile.EXIT
            taken.add(exit_pos)
            layout.rune = self._free_cell([rng.choice(rooms[1:-1] or rooms[-1:])], taken, rng)
        for _ in range(mob_count):
            layout.mob_spots.append((self._free_cell(rooms[1:], taken, rng), None))
        layout.map = GameMap(grid)
        return layout

    def _place_rooms(self, grid: list[list[Tile]], rng: Random) -> list[Room]:
        rooms: list[Room] = []
        for _ in range(50 * self.max_rooms):
            if len(rooms) == self.max_rooms:
                break
            width = rng.randint(5, min(12, self.width - 3))
            height = rng.randint(3, min(6, self.height - 3))
            room = Room(
                rng.randint(1, self.width - width - 1),
                rng.randint(1, self.height - height - 1),
                width,
                height,
            )
            if any(room.intersects(other) for other in rooms):
                continue
            for cell in room.cells():
                grid[cell.y][cell.x] = Tile.FLOOR
            if rooms:
                self._dig_corridor(grid, rooms[-1].center, room.center, rng)
            rooms.append(room)
        if len(rooms) < 2:
            raise RuntimeError("не удалось разместить комнаты: карта слишком мала")
        return rooms

    @staticmethod
    def _dig_corridor(grid: list[list[Tile]], a: Position, b: Position, rng: Random) -> None:
        corner = Position(b.x, a.y) if rng.random() < 0.5 else Position(a.x, b.y)
        for start, end in ((a, corner), (corner, b)):
            for x in range(min(start.x, end.x), max(start.x, end.x) + 1):
                for y in range(min(start.y, end.y), max(start.y, end.y) + 1):
                    if grid[y][x] is Tile.WALL:
                        grid[y][x] = Tile.FLOOR

    @staticmethod
    def _free_cell(rooms: list[Room], taken: set[Position], rng: Random) -> Position:
        free = [cell for room in rooms for cell in room.cells() if cell not in taken]
        if not free:
            raise RuntimeError("в комнатах нет свободных клеток")
        cell = rng.choice(free)
        taken.add(cell)
        return cell
