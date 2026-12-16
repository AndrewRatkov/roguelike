from random import Random

import pytest

from roguelike.domain.combat import damage_dealt, exchange_blows
from roguelike.domain.entities import XP_PER_LEVEL
from roguelike.domain.geometry import Direction, Position
from roguelike.domain.state import MoveOutcome, RunStatus
from tests.factories import make_mob, make_player, make_state


def test_damage_is_attack_minus_defense_but_at_least_one() -> None:
    assert damage_dealt(make_player(attack=5), make_mob(Position(0, 0), defense=2)) == 3
    assert damage_dealt(make_player(attack=1), make_mob(Position(0, 0), defense=4)) == 1


def test_both_sides_deal_damage() -> None:
    player = make_player(attack=3, defense=1)
    mob = make_mob(Position(2, 1), max_hp=10, attack=4, defense=1)
    exchange_blows(player, mob, Random(0))
    assert mob.hp == 10 - 2
    assert player.hp == 20 - 3


def test_dead_defender_does_not_strike_back() -> None:
    player = make_player(attack=10)
    mob = make_mob(Position(2, 1), max_hp=5, attack=4)
    report = exchange_blows(player, mob, Random(0))
    assert mob.is_dead
    assert player.hp == player.max_hp
    assert report.killed == [mob]


def test_entity_dies_at_zero_hp() -> None:
    mob = make_mob(Position(0, 0), max_hp=3)
    mob.take_damage(2)
    assert not mob.is_dead
    mob.take_damage(1)
    assert mob.is_dead


def test_player_bumping_into_mob_attacks_instead_of_moving() -> None:
    mob = make_mob(Position(2, 1), max_hp=10)
    state = make_state(make_player(Position(1, 1)), [mob])
    assert state.move(state.player, Direction.RIGHT, Random(0)) is MoveOutcome.ATTACKED
    assert state.player.pos == Position(1, 1)
    assert mob.hp < mob.max_hp
    assert state.player.hp < state.player.max_hp


def test_mob_bumping_into_player_attacks() -> None:
    mob = make_mob(Position(2, 1), attack=5)
    state = make_state(make_player(Position(1, 1)), [mob])
    assert state.move(mob, Direction.LEFT, Random(0)) is MoveOutcome.ATTACKED
    assert state.player.hp == 20 - 4


def test_mobs_do_not_attack_each_other() -> None:
    first, second = make_mob(Position(2, 1)), make_mob(Position(3, 1))
    state = make_state(make_player(Position(5, 5)), [first, second])
    assert state.move(first, Direction.RIGHT, Random(0)) is MoveOutcome.BLOCKED
    assert second.hp == second.max_hp


def test_killing_mob_removes_it_and_grants_xp() -> None:
    mob = make_mob(Position(2, 1), max_hp=1, xp_reward=4)
    state = make_state(make_player(Position(1, 1)), [mob])
    state.move(state.player, Direction.RIGHT, Random(0))
    assert state.level.mobs == []
    assert state.player.xp == 4


def test_player_death_ends_run() -> None:
    player = make_player(Position(1, 1), max_hp=3, defense=0)
    mob = make_mob(Position(2, 1), attack=5)
    state = make_state(player, [mob])
    state.move(mob, Direction.LEFT, Random(0))
    assert player.is_dead
    assert state.status is RunStatus.DEAD


def test_player_hit_confuses_mob_when_lucky() -> None:
    player = make_player(confuse_chance=1.0, confuse_turns=4)
    mob = make_mob(Position(2, 1), max_hp=50)
    exchange_blows(player, mob, Random(0))
    assert mob.is_confused


def test_no_confusion_without_chance() -> None:
    mob = make_mob(Position(2, 1), max_hp=50)
    exchange_blows(make_player(confuse_chance=0.0), mob, Random(0))
    assert not mob.is_confused


def test_level_up_raises_stats() -> None:
    player = make_player(max_hp=20, attack=3, defense=1)
    assert player.gain_xp(XP_PER_LEVEL) == 1
    assert (player.level, player.xp) == (2, 0)
    assert (player.max_hp, player.hp, player.attack, player.defense) == (25, 25, 4, 2)


def test_xp_carries_over_and_allows_several_levels() -> None:
    player = make_player()
    # 10 до 2-го уровня + 20 до 3-го + 5 сверху
    assert player.gain_xp(35) == 2
    assert (player.level, player.xp) == (3, 5)


def test_not_enough_xp_keeps_level() -> None:
    player = make_player()
    assert player.gain_xp(XP_PER_LEVEL - 1) == 0
    assert player.level == 1


@pytest.mark.parametrize("amount", [-1])
def test_negative_values_rejected(amount: int) -> None:
    with pytest.raises(ValueError):
        make_player().gain_xp(amount)
    with pytest.raises(ValueError):
        make_player().take_damage(amount)
