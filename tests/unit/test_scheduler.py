from random import Random

from roguelike.controller.commands import MoveCommand, WaitCommand
from roguelike.controller.scheduler import ACTION_COST, TurnScheduler
from roguelike.domain.behaviors import AggressiveBehavior, PassiveBehavior
from roguelike.domain.geometry import Direction, Position
from roguelike.domain.state import GameState
from tests.factories import make_mob, make_player, make_state


def start_state(*mobs_speed: int) -> GameState:
    mobs = [
        make_mob(Position(7, 1 + i), AggressiveBehavior(), speed=speed)
        for i, speed in enumerate(mobs_speed)
    ]
    state = make_state(make_player(Position(1, 1)), mobs)
    state.player.energy = ACTION_COST
    return state


def test_normal_mob_acts_once_per_player_turn() -> None:
    state = start_state(100)
    mob = state.level.mobs[0]
    TurnScheduler().advance(state, Random(0))
    assert mob.pos == Position(6, 1)
    assert state.player.energy == ACTION_COST


def test_fast_mob_acts_twice_and_slow_mob_every_other_turn() -> None:
    state = start_state(200, 50)
    fast, slow = state.level.mobs
    fast_start, slow_start = fast.pos, slow.pos
    scheduler = TurnScheduler()
    scheduler.advance(state, Random(0))
    assert fast.pos.manhattan(fast_start) == 2
    assert slow.pos == slow_start
    scheduler.advance(state, Random(0))
    assert slow.pos.manhattan(slow_start) == 1


def test_confusion_wears_off_after_mob_turns() -> None:
    state = start_state(100)
    mob = state.level.mobs[0]
    mob.confuse(2)
    scheduler = TurnScheduler()
    scheduler.advance(state, Random(0))
    assert mob.is_confused
    scheduler.advance(state, Random(0))
    assert not mob.is_confused
    assert isinstance(mob.behavior, AggressiveBehavior)


def test_blocked_move_does_not_spend_turn() -> None:
    state = make_state(make_player(Position(1, 1)))
    assert not MoveCommand(Direction.UP).execute(state, Random(0)).spent_turn
    assert MoveCommand(Direction.RIGHT).execute(state, Random(0)).spent_turn
    assert state.player.pos == Position(2, 1)
    assert WaitCommand().execute(state, Random(0)).spent_turn


def test_passive_mob_never_moves() -> None:
    state = make_state(make_player(Position(1, 1)), [make_mob(Position(3, 1), PassiveBehavior())])
    for _ in range(5):
        TurnScheduler().advance(state, Random(0))
    assert state.level.mobs[0].pos == Position(3, 1)
