"""Состояния моба: «всё ок» и «паника»."""

from random import Random

import pytest

from roguelike.controller.scheduler import TurnScheduler
from roguelike.domain.behaviors import (
    AggressiveBehavior,
    ConfusedBehavior,
    CowardBehavior,
    MoveAction,
    PassiveBehavior,
)
from roguelike.domain.combat import exchange_blows
from roguelike.domain.geometry import Direction, Position
from roguelike.domain.mob_states import CalmState, PanicState
from tests.factories import make_mob, make_player, make_state


def test_new_mob_is_calm_with_its_strategy() -> None:
    strategy = AggressiveBehavior()
    mob = make_mob(Position(3, 3), strategy, max_hp=10)
    assert isinstance(mob.state, CalmState)
    assert mob.behavior is strategy and mob.base_behavior is strategy


def test_low_health_switches_to_panic_and_coward_strategy() -> None:
    mob = make_mob(Position(3, 3), AggressiveBehavior(), max_hp=10)
    mob.take_damage(7)  # 3 HP: порог 0.3 × 10 = 3, ещё не ниже
    assert not mob.is_panicking
    mob.take_damage(1)  # 2 HP < 3
    assert isinstance(mob.state, PanicState)
    assert isinstance(mob.behavior, CowardBehavior)
    assert isinstance(mob.base_behavior, AggressiveBehavior)


def test_panicking_aggressive_mob_runs_away_instead_of_attacking() -> None:
    mob = make_mob(Position(3, 1), AggressiveBehavior(), max_hp=10)
    state = make_state(make_player(Position(2, 1)), [mob])
    assert mob.behavior.next_action(mob, state, Random(0)) == MoveAction(Direction.LEFT)
    mob.take_damage(8)
    action = mob.behavior.next_action(mob, state, Random(0))
    assert isinstance(action, MoveAction)
    assert mob.pos.shifted(action.direction).manhattan(state.player.pos) == 2


def test_coward_mob_behaves_the_same_in_panic() -> None:
    strategy = CowardBehavior()
    mob = make_mob(Position(3, 3), strategy, max_hp=10)
    mob.take_damage(8)
    assert mob.is_panicking
    assert mob.behavior is strategy


def test_recovery_above_threshold_restores_original_strategy() -> None:
    strategy = PassiveBehavior()
    mob = make_mob(Position(3, 3), strategy, max_hp=10)
    mob.take_damage(8)  # 2 HP — паника
    mob.heal(1)  # 3 HP — ровно порог: ещё паника
    assert mob.is_panicking
    mob.heal(1)  # 4 HP > 3
    assert isinstance(mob.state, CalmState)
    assert mob.behavior is strategy


def test_heal_never_exceeds_max_hp() -> None:
    mob = make_mob(Position(3, 3), max_hp=10)
    mob.take_damage(2)
    mob.heal(100)
    assert mob.hp == 10
    with pytest.raises(ValueError):
        mob.heal(-1)


def test_panic_keeps_active_confusion_and_applies_after_it() -> None:
    mob = make_mob(Position(3, 3), AggressiveBehavior(), max_hp=10)
    mob.confuse(1)
    mob.take_damage(8)
    assert isinstance(mob.behavior, ConfusedBehavior)
    assert isinstance(mob.behavior.inner, CowardBehavior)
    mob.behavior = mob.behavior.advance()  # оглушение закончилось
    assert isinstance(mob.behavior, CowardBehavior)


def test_zero_threshold_disables_panic() -> None:
    mob = make_mob(Position(3, 3), max_hp=10)
    mob.panic_threshold = 0
    mob.take_damage(9)
    assert not mob.is_panicking


def test_regeneration_every_n_turns() -> None:
    mob = make_mob(Position(3, 3), max_hp=10)
    mob.regen_interval = 3
    mob.take_damage(5)
    for _ in range(2):
        mob.end_turn()
    assert mob.hp == 5
    mob.end_turn()
    assert mob.hp == 6


def test_clone_of_panicking_mob_is_calm() -> None:
    strategy = AggressiveBehavior()
    mob = make_mob(Position(3, 3), strategy, max_hp=10)
    mob.take_damage(8)
    copy = mob.clone(Position(4, 4))
    assert isinstance(copy.state, CalmState)
    assert isinstance(copy.behavior, AggressiveBehavior)
    assert copy.behavior is not strategy


def test_combat_reports_panic() -> None:
    mob = make_mob(Position(2, 1), AggressiveBehavior(), max_hp=10, defense=0)
    report = exchange_blows(make_player(attack=8), mob, Random(0))
    assert mob.is_panicking
    assert "Крыса в панике!" in report.messages


def test_mob_recovers_over_turns_and_returns_to_fight() -> None:
    mob = make_mob(Position(9, 5), AggressiveBehavior(), max_hp=10, sight_radius=2)
    mob.regen_interval = 1
    state = make_state(make_player(Position(1, 1)), [mob])
    state.player.energy = 100
    mob.take_damage(8)
    assert mob.is_panicking
    scheduler = TurnScheduler()
    for _ in range(3):
        scheduler.advance(state, Random(0))
    assert not mob.is_panicking
    assert isinstance(mob.behavior, AggressiveBehavior)
    assert "Крыса приходит в себя." in state.log
