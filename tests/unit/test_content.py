from pathlib import Path
from random import Random
from typing import Any

import pytest

from roguelike.content.factories import STYLES, NoMobForRoleError, PrototypeMobFactory
from roguelike.content.mobs import ContentError, Role, parse_style
from roguelike.domain.behaviors import (
    AggressiveBehavior,
    CowardBehavior,
    PassiveBehavior,
    ReplicatingBehavior,
)
from roguelike.domain.geometry import Position
from tests.data import CONTENT_DIR, fantasy, scifi

RAT: dict[str, Any] = {
    "name": "Крыса",
    "symbol": "r",
    "role": "aggressive",
    "hp": 4,
    "attack": 2,
    "defense": 0,
    "speed": 100,
    "xp": 2,
    "sight": 6,
    "min_depth": 1,
    "weight": 10,
}


def style(**mobs: dict[str, Any]) -> dict[str, Any]:
    return {"title": "Тест", "mobs": {"rat": RAT, **mobs}}


@pytest.mark.parametrize("name", sorted(STYLES))
def test_every_style_covers_all_roles(name: str) -> None:
    factory = STYLES[name].load(CONTENT_DIR)
    assert factory.available_roles(1) >= {Role.AGGRESSIVE, Role.PASSIVE, Role.COWARD}
    assert factory.available_roles(6) == set(Role)


@pytest.mark.parametrize(
    ("role", "behavior"),
    [
        (Role.AGGRESSIVE, AggressiveBehavior),
        (Role.PASSIVE, PassiveBehavior),
        (Role.COWARD, CowardBehavior),
        (Role.REPLICATING, ReplicatingBehavior),
    ],
)
def test_factory_methods_create_mobs_of_their_role(role: Role, behavior: type) -> None:
    mob = fantasy().create(role, Position(3, 4), depth=6, rng=Random(0))
    assert isinstance(mob.behavior, behavior)
    assert mob.pos == Position(3, 4)


def test_styles_produce_different_families() -> None:
    rng = Random(0)
    fantasy_names = {fantasy().create_aggressive(Position(1, 1), 6, rng).name for _ in range(50)}
    scifi_names = {scifi().create_aggressive(Position(1, 1), 6, rng).name for _ in range(50)}
    assert "Скелет-шахтёр" in fantasy_names
    assert "Киборг-бензопильщик" in scifi_names
    assert not fantasy_names & scifi_names


def test_factory_respects_depth() -> None:
    factory = PrototypeMobFactory(
        parse_style(style(golem={**RAT, "name": "Голем", "min_depth": 3}))
    )
    rng = Random(1)
    assert {factory.create_aggressive(Position(0, 0), 1, rng).name for _ in range(30)} == {"Крыса"}
    assert {factory.create_aggressive(Position(0, 0), 3, rng).name for _ in range(100)} == {
        "Крыса",
        "Голем",
    }
    with pytest.raises(NoMobForRoleError):
        factory.create_coward(Position(0, 0), 1, rng)


def test_created_mobs_are_independent_clones() -> None:
    factory = fantasy()
    first = factory.create_coward(Position(1, 1), 1, Random(0))
    second = factory.create_coward(Position(2, 2), 1, Random(0))
    assert first is not second
    assert first.behavior is not second.behavior
    first.take_damage(1)
    assert second.hp == second.max_hp


@pytest.mark.parametrize(
    "override",
    [
        {"role": "sleepy"},
        {"hp": 0},
        {"attack": "много"},
        {"symbol": "rr"},
        {"speed": True},
        {"name": ""},
    ],
)
def test_invalid_mob_rejected(override: dict[str, Any]) -> None:
    with pytest.raises(ContentError):
        parse_style(style(bad={**RAT, **override}))


def test_replicating_mob_needs_chance() -> None:
    mold = {**RAT, "role": "replicating"}
    with pytest.raises(ContentError):
        parse_style(style(mold=mold))
    with pytest.raises(ContentError):
        parse_style(style(mold={**mold, "replicate_chance": 1.5}))
    kinds = parse_style(style(mold={**mold, "replicate_chance": 0.2})).kinds
    assert kinds["mold"].replicate_chance == 0.2


def test_style_requires_aggressive_mob_from_first_depth() -> None:
    with pytest.raises(ContentError):
        parse_style({"title": "Тест", "mobs": {"rat": {**RAT, "min_depth": 2}}})
    with pytest.raises(ContentError):
        parse_style({"title": "Тест", "mobs": {}})


def test_missing_style_file_rejected(tmp_path: Path) -> None:
    with pytest.raises(ContentError):
        STYLES["fantasy"].load(tmp_path)


def test_panic_and_regen_read_from_content() -> None:
    kinds = parse_style(style(turret={**RAT, "panic": 0, "regen": 0})).kinds
    assert (kinds["turret"].panic_threshold, kinds["turret"].regen_interval) == (0, 0)
    assert kinds["rat"].panic_threshold == 0.3
    mob = kinds["turret"].make_prototype()
    assert (mob.panic_threshold, mob.regen_interval) == (0, 0)
    with pytest.raises(ContentError):
        parse_style(style(bad={**RAT, "panic": 1}))
    with pytest.raises(ContentError):
        parse_style(style(bad={**RAT, "regen": -1}))
