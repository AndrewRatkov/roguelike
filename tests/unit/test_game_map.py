import pytest

from roguelike.domain.game_map import GameMap, Tile
from roguelike.domain.geometry import Position
from roguelike.domain.pathfinding import first_step

MAP = GameMap.from_rows(
    [
        "#######",
        "#..#..#",
        "#..#..#",
        "#.....>",
        "#######",
    ]
)


def test_from_rows_reads_tiles() -> None:
    assert (MAP.width, MAP.height) == (7, 5)
    assert MAP.tile_at(Position(0, 0)) is Tile.WALL
    assert MAP.tile_at(Position(1, 1)) is Tile.FLOOR
    assert MAP.tile_at(Position(6, 3)) is Tile.EXIT


def test_outside_is_wall() -> None:
    assert MAP.tile_at(Position(-1, 0)) is Tile.WALL
    assert not MAP.is_walkable(Position(100, 100))


@pytest.mark.parametrize("rows", [[], ["##", "#"], ["#x#"]])
def test_invalid_maps_rejected(rows: list[str]) -> None:
    with pytest.raises(ValueError):
        GameMap.from_rows(rows)


def test_wall_blocks_line_of_sight() -> None:
    assert not MAP.has_line_of_sight(Position(1, 1), Position(5, 1))
    assert MAP.has_line_of_sight(Position(1, 3), Position(5, 3))
    assert MAP.has_line_of_sight(Position(1, 1), Position(2, 2))


def test_first_step_goes_around_wall() -> None:
    step = first_step(MAP, Position(2, 1), Position(4, 1), lambda _: False, max_depth=20)
    assert step is not None
    assert Position(2, 1).shifted(step) == Position(2, 2)


def test_first_step_respects_blocked_cells_and_depth() -> None:
    blocked = {Position(3, 3)}
    assert first_step(MAP, Position(2, 1), Position(4, 1), blocked.__contains__, 20) is None
    assert first_step(MAP, Position(1, 1), Position(5, 1), lambda _: False, max_depth=3) is None
