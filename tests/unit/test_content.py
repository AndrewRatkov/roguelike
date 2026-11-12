from pathlib import Path
from random import Random
from typing import Any

import pytest

from roguelike.content.mobs import BEHAVIORS, ContentError, parse_mob_kinds
from roguelike.content.registry import ContentRegistry
from roguelike.domain.behaviors import CowardBehavior
from roguelike.domain.geometry import Position

CONTENT_DIR = Path(__file__).resolve().parents[2] / "data" / "content"

VALID: dict[str, Any] = {
    "name": "Крыса",
    "symbol": "r",
    "hp": 4,
    "attack": 2,
    "defense": 0,
    "speed": 100,
    "behavior": "aggressive",
    "xp": 2,
    "sight": 6,
    "min_depth": 1,
    "weight": 10,
}


def test_game_content_loads_and_covers_all_behaviors() -> None:
    registry = ContentRegistry.load(CONTENT_DIR)
    kinds = registry.mob_kinds.values()
    assert len(kinds) >= 3
    assert {kind.behavior for kind in kinds} == set(BEHAVIORS)


def test_spawn_creates_independent_behaviors() -> None:
    kind = parse_mob_kinds({"bat": {**VALID, "behavior": "coward"}})["bat"]
    first, second = kind.spawn(Position(1, 1)), kind.spawn(Position(2, 2))
    assert isinstance(first.behavior, CowardBehavior)
    assert first.behavior is not second.behavior
    assert (first.hp, first.attack, first.xp_reward) == (4, 2, 2)


@pytest.mark.parametrize(
    "override",
    [
        {"behavior": "sleepy"},
        {"hp": 0},
        {"attack": "много"},
        {"symbol": "rr"},
        {"speed": True},
        {"name": ""},
    ],
)
def test_invalid_mob_rejected(override: dict[str, Any]) -> None:
    with pytest.raises(ContentError):
        parse_mob_kinds({"bad": {**VALID, **override}})


def test_missing_field_rejected() -> None:
    data = {key: value for key, value in VALID.items() if key != "xp"}
    with pytest.raises(ContentError):
        parse_mob_kinds({"bad": data})


def test_random_mob_respects_depth() -> None:
    registry = ContentRegistry(parse_mob_kinds({"rat": VALID, "golem": {**VALID, "min_depth": 3}}))
    rng = Random(1)
    assert {registry.random_mob_kind(1, rng).id for _ in range(30)} == {"rat"}
    assert {registry.random_mob_kind(3, rng).id for _ in range(100)} == {"rat", "golem"}
    with pytest.raises(LookupError):
        ContentRegistry({}).random_mob_kind(1, rng)


def test_missing_directory_rejected(tmp_path: Path) -> None:
    with pytest.raises(ContentError):
        ContentRegistry.load(tmp_path)
