"""Процедурная генерация уровня из прямоугольных комнат и коридоров."""

from dataclasses import dataclass
from random import Random

from roguelike.content.registry import ContentRegistry
from roguelike.domain.game_map import GameMap, Tile
from roguelike.domain.geometry import Position
from roguelike.domain.state import Level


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


class RoomsLevelGenerator:
    """Генератор уровней: случайные комнаты, соединённые Г-образными коридорами.

    Комнаты соединяются по порядку создания, поэтому уровень всегда связен.
    Игрок начинает в первой комнате, выход — в последней, руна — в одной из
    остальных. На последнем ярусе вместо выхода и руны лежит Каменная Печать.
    """

    def __init__(
        self,
        registry: ContentRegistry,
        width: int = 60,
        height: int = 18,
        max_rooms: int = 9,
    ) -> None:
        """Создаёт генератор.

        Args:
            registry: Источник видов мобов.
            width: Ширина карты.
            height: Высота карты.
            max_rooms: Сколько комнат пытаться разместить.
        """
        self.registry = registry
        self.width = width
        self.height = height
        self.max_rooms = max_rooms

    def generate(self, depth: int, rng: Random, final: bool = False) -> Level:
        """Создаёт уровень для яруса ``depth``.

        Args:
            depth: Номер яруса; влияет на число и виды мобов.
            rng: Источник случайности.
            final: Последний ярус: вместо выхода и руны — Каменная Печать.
        """
        grid = [[Tile.WALL] * self.width for _ in range(self.height)]
        rooms = self._place_rooms(grid, rng)
        start = rooms[0].center
        level_rune: Position | None = None
        level_seal: Position | None = None
        taken = {start}
        if final:
            level_seal = self._free_cell(rooms[-1], taken, rng)
            taken.add(level_seal)
        else:
            exit_pos = rooms[-1].center
            grid[exit_pos.y][exit_pos.x] = Tile.EXIT
            taken.add(exit_pos)
            rune_room = rng.choice(rooms[1:-1]) if len(rooms) > 2 else rooms[-1]
            level_rune = self._free_cell(rune_room, taken, rng)
            taken.add(level_rune)

        level = Level(GameMap(grid), depth=depth, start=start, rune=level_rune, seal=level_seal)
        for _ in range(self.mob_count(depth)):
            room = rng.choice(rooms[1:])
            pos = self._free_cell(room, taken, rng)
            taken.add(pos)
            level.add_mob(self.registry.random_mob_kind(depth, rng).spawn(pos))
        return level

    @staticmethod
    def mob_count(depth: int) -> int:
        """Число мобов на ярусе."""
        return 3 + 2 * depth

    def _place_rooms(self, grid: list[list[Tile]], rng: Random) -> list[Room]:
        rooms: list[Room] = []
        for _ in range(50 * self.max_rooms):
            if len(rooms) == self.max_rooms:
                break
            width, height = rng.randint(5, 12), rng.randint(3, 6)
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
    def _free_cell(room: Room, taken: set[Position], rng: Random) -> Position:
        free = [cell for cell in room.cells() if cell not in taken]
        if not free:
            raise RuntimeError("в комнате нет свободных клеток")
        return rng.choice(free)
