from collections import deque
from pathlib import Path
from random import Random

from hypothesis import given, settings
from hypothesis import strategies as st

from roguelike.content.registry import ContentRegistry
from roguelike.domain.game_map import GameMap, Tile
from roguelike.domain.geometry import Position
from roguelike.generation.rooms import Room, RoomsLevelGenerator

REGISTRY = ContentRegistry.load(Path(__file__).resolve().parents[2] / "data" / "content")


def reachable(game_map: GameMap, start: Position) -> set[Position]:
    seen, queue = {start}, deque([start])
    while queue:
        for nxt in queue.popleft().neighbors():
            if nxt not in seen and game_map.is_walkable(nxt):
                seen.add(nxt)
                queue.append(nxt)
    return seen


@settings(max_examples=40, deadline=None)
@given(seed=st.integers(), depth=st.integers(1, 5))
def test_level_is_connected_and_complete(seed: int, depth: int) -> None:
    level = RoomsLevelGenerator(REGISTRY).generate(depth, Random(seed))
    area = reachable(level.map, level.start)
    exits = [p for p in area if level.map.tile_at(p) is Tile.EXIT]
    assert len(exits) == 1
    assert level.rune is not None and level.rune in area
    assert level.seal is None
    assert len(level.mobs) == RoomsLevelGenerator.mob_count(depth)
    occupied = [mob.pos for mob in level.mobs]
    assert len(set(occupied)) == len(occupied)
    assert all(pos in area and pos not in (level.start, level.rune) for pos in occupied)
    assert all(REGISTRY.mob_kind(mob.kind_id).min_depth <= depth for mob in level.mobs)


@settings(max_examples=20, deadline=None)
@given(seed=st.integers())
def test_final_level_has_seal_instead_of_exit(seed: int) -> None:
    level = RoomsLevelGenerator(REGISTRY).generate(6, Random(seed), final=True)
    assert level.rune is None
    assert level.seal is not None and level.seal in reachable(level.map, level.start)
    assert not any(
        level.map.tile_at(Position(x, y)) is Tile.EXIT
        for y in range(level.map.height)
        for x in range(level.map.width)
    )


def test_same_seed_gives_same_level() -> None:
    first = RoomsLevelGenerator(REGISTRY).generate(2, Random(7))
    second = RoomsLevelGenerator(REGISTRY).generate(2, Random(7))
    assert [mob.pos for mob in first.mobs] == [mob.pos for mob in second.mobs]
    assert (first.start, first.rune) == (second.start, second.rune)


def test_rooms_intersection_respects_margin() -> None:
    room = Room(1, 1, 3, 3)
    assert room.intersects(Room(4, 1, 3, 3))
    assert not room.intersects(Room(5, 1, 3, 3))
