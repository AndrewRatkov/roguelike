"""Сценарии боя через команды и планировщик ходов."""

from collections.abc import Iterable
from random import Random

from roguelike.controller.commands import Command, MoveCommand, WaitCommand
from roguelike.controller.scheduler import ACTION_COST, TurnScheduler
from roguelike.domain.behaviors import AggressiveBehavior
from roguelike.domain.geometry import Direction, Position
from roguelike.domain.state import GameState, RunStatus
from tests.factories import make_mob, make_player, make_state


def play(state: GameState, commands: Iterable[Command], rng: Random) -> None:
    scheduler = TurnScheduler()
    for command in commands:
        if state.status is not RunStatus.IN_PROGRESS:
            break
        if command.execute(state, rng).spent_turn:
            scheduler.advance(state, rng)


def test_aggressive_mob_approaches_and_is_killed_for_xp() -> None:
    player = make_player(Position(1, 3), attack=4, defense=1)
    player.energy = ACTION_COST
    rat = make_mob(Position(6, 3), AggressiveBehavior(), max_hp=6, attack=2, xp_reward=10)
    state = make_state(player, [rat])
    rng = Random(42)

    # Игрок стоит на месте и ждёт крысу, затем бьёт её, пока она жива.
    play(state, [WaitCommand()] * 3, rng)
    assert rat.pos.manhattan(player.pos) <= 2
    play(state, [MoveCommand(Direction.RIGHT)] * 6, rng)

    assert state.level.mobs == []
    assert player.level == 2
    assert state.status is RunStatus.IN_PROGRESS
    assert any("Новый уровень" in message for message in state.log)


def test_strong_mob_kills_player() -> None:
    player = make_player(Position(1, 1), max_hp=5, defense=0)
    player.energy = ACTION_COST
    golem = make_mob(Position(3, 1), AggressiveBehavior(), max_hp=100, attack=3)
    state = make_state(player, [golem])
    play(state, [MoveCommand(Direction.RIGHT)] * 10, Random(0))
    assert state.status is RunStatus.DEAD
