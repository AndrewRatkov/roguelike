from collections import deque
from pathlib import Path
from random import Random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from roguelike.content.mobs import Role
from roguelike.domain.behaviors import ReplicatingBehavior
from roguelike.domain.game_map import GameMap, Tile
from roguelike.domain.geometry import Position
from roguelike.domain.state import Level
from roguelike.generation.builder import BuilderError, LevelBuilder
from roguelike.generation.campaign import Campaign, CampaignError
from roguelike.generation.level_file import LevelFileError, load_level_file, parse_level_map
from roguelike.generation.rooms import Room
from tests.data import LEVELS_DIR, fantasy, scifi

FACTORY = fantasy()


def reachable(game_map: GameMap, start: Position) -> set[Position]:
    seen, queue = {start}, deque([start])
    while queue:
        for nxt in queue.popleft().neighbors():
            if nxt not in seen and game_map.is_walkable(nxt):
                seen.add(nxt)
                queue.append(nxt)
    return seen


def generated(depth: int, seed: int, final: bool = False) -> Level:
    return (
        LevelBuilder(Random(seed))
        .generated()
        .depth(depth)
        .final(final)
        .mob_factory(FACTORY)
        .build()
    )


@settings(max_examples=40, deadline=None)
@given(seed=st.integers(), depth=st.integers(1, 5))
def test_generated_level_is_connected_and_complete(seed: int, depth: int) -> None:
    level = generated(depth, seed)
    area = reachable(level.map, level.start)
    assert sum(level.map.tile_at(p) is Tile.EXIT for p in area) == 1
    assert level.rune is not None and level.rune in area
    assert level.seal is None
    assert len(level.mobs) == LevelBuilder.mob_count(depth)
    occupied = [mob.pos for mob in level.mobs]
    assert len(set(occupied)) == len(occupied)
    assert all(pos in area and pos not in (level.start, level.rune) for pos in occupied)
    replicating = [m for m in level.mobs if isinstance(m.behavior, ReplicatingBehavior)]
    assert len(replicating) <= 1


@settings(max_examples=20, deadline=None)
@given(seed=st.integers())
def test_final_generated_level_has_seal_instead_of_exit(seed: int) -> None:
    level = generated(6, seed, final=True)
    assert level.rune is None
    assert level.seal is not None and level.seal in reachable(level.map, level.start)
    assert all(
        level.map.tile_at(Position(x, y)) is not Tile.EXIT
        for y in range(level.map.height)
        for x in range(level.map.width)
    )


def test_builder_size_controls_generated_map() -> None:
    level = LevelBuilder(Random(1)).generated().size(30, 12).mob_factory(FACTORY).build()
    assert (level.map.width, level.map.height) == (30, 12)


def test_same_seed_gives_same_level() -> None:
    first, second = generated(2, 7), generated(2, 7)
    assert [(m.pos, m.name) for m in first.mobs] == [(m.pos, m.name) for m in second.mobs]
    assert (first.start, first.rune) == (second.start, second.rune)


def test_builder_requires_source_and_factory() -> None:
    with pytest.raises(BuilderError, match="источник"):
        LevelBuilder(Random(0)).mob_factory(FACTORY).build()
    with pytest.raises(BuilderError, match="фабрика"):
        LevelBuilder(Random(0)).generated().build()


def test_builder_rejects_tiny_map_and_bad_depth() -> None:
    with pytest.raises(BuilderError):
        LevelBuilder(Random(0)).generated().size(5, 5).mob_factory(FACTORY).build()
    with pytest.raises(BuilderError):
        LevelBuilder(Random(0)).generated().depth(0).mob_factory(FACTORY).build()


def test_builder_loads_level_from_file_with_style_mobs() -> None:
    path = LEVELS_DIR / "01-upper-adits.toml"
    level = LevelBuilder(Random(0)).from_file(path).mob_factory(scifi()).build()
    assert level.name == "Верхние штольни"
    assert level.rune is not None and level.map.tile_at(Position(37, 12)) is Tile.EXIT
    names = {mob.name for mob in level.mobs}
    assert names <= {"Крысобот", "Ремонтный дрон", "Сломанная турель"}


def test_builder_checks_file_size_when_size_given() -> None:
    path = LEVELS_DIR / "01-upper-adits.toml"
    builder = LevelBuilder(Random(0)).from_file(path).mob_factory(FACTORY)
    builder.size(40, 14).build()
    with pytest.raises(BuilderError, match="размер"):
        builder.size(60, 18).build()


def test_builder_rejects_file_role_missing_at_depth(tmp_path: Path) -> None:
    path = tmp_path / "level.toml"
    path.write_text('map = """\n######\n#@m&>#\n######\n"""\n', encoding="utf-8")
    with pytest.raises(BuilderError, match="replicating"):
        LevelBuilder(Random(0)).from_file(path).depth(1).mob_factory(FACTORY).build()
    level = LevelBuilder(Random(0)).from_file(path).depth(2).mob_factory(FACTORY).build()
    assert isinstance(level.mobs[0].behavior, ReplicatingBehavior)


def test_level_file_roles() -> None:
    layout = parse_level_map(["#######", "#@apcm#", "#&...>#", "#######"], final=False)
    assert [role for _, role in layout.mob_spots] == [
        Role.AGGRESSIVE,
        Role.PASSIVE,
        Role.COWARD,
        Role.REPLICATING,
    ]
    assert layout.map.is_walkable(Position(2, 1))


@pytest.mark.parametrize(
    ("rows", "final"),
    [
        (["#####", "#@&>", "#####"], False),  # не прямоугольник
        (["#####", "#.&>#", "#####"], False),  # нет старта
        (["#####", "#@.>#", "#####"], False),  # нет руны
        (["#####", "#@&>#", "#####"], True),  # выход на последнем ярусе
        (["#####", "#@*.#", "#####"], False),  # Печать не на последнем
        (["#######", "#@&#.>#", "#######"], False),  # выход недостижим
        (["#####", "#@&x>", "#####"], False),  # неизвестный символ
    ],
)
def test_invalid_level_maps_rejected(rows: list[str], final: bool) -> None:
    with pytest.raises(LevelFileError):
        parse_level_map(rows, final)


def test_shipped_level_files_are_valid() -> None:
    campaign = Campaign.load(LEVELS_DIR / "campaign.toml")
    assert campaign.depths == 6
    for depth, path in campaign.files.items():
        load_level_file(path, final=depth == campaign.depths)


def test_bad_campaign_rejected(tmp_path: Path) -> None:
    path = tmp_path / "campaign.toml"
    path.write_text('depths = 3\n[files]\n5 = "x.toml"\n', encoding="utf-8")
    with pytest.raises(CampaignError):
        Campaign.load(path)
    with pytest.raises(CampaignError):
        Campaign.load(tmp_path / "missing.toml")


def test_rooms_intersection_respects_margin() -> None:
    room = Room(1, 1, 3, 3)
    assert room.intersects(Room(4, 1, 3, 3))
    assert not room.intersects(Room(5, 1, 3, 3))
