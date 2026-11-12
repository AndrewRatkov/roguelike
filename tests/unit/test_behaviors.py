from random import Random

from hypothesis import given
from hypothesis import strategies as st

from roguelike.domain.behaviors import (
    WAIT,
    AggressiveBehavior,
    BehaviorDecorator,
    ConfusedBehavior,
    CowardBehavior,
    MoveAction,
    PassiveBehavior,
)
from roguelike.domain.geometry import Direction, Position
from tests.factories import make_mob, make_player, make_state

WALLED = [
    "#########",
    "#...#...#",
    "#...#...#",
    "#########",
]


def test_aggressive_moves_towards_visible_player() -> None:
    mob = make_mob(Position(5, 1), AggressiveBehavior())
    state = make_state(make_player(Position(1, 1)), [mob])
    assert mob.behavior.next_action(mob, state, Random(0)) == MoveAction(Direction.LEFT)


def test_aggressive_waits_when_player_hidden_behind_wall() -> None:
    mob = make_mob(Position(6, 1), AggressiveBehavior())
    state = make_state(make_player(Position(2, 1)), [mob], rows=WALLED)
    assert mob.behavior.next_action(mob, state, Random(0)) == WAIT


def test_aggressive_waits_when_player_out_of_sight_radius() -> None:
    mob = make_mob(Position(9, 5), AggressiveBehavior(), sight_radius=3)
    state = make_state(make_player(Position(1, 1)), [mob])
    assert mob.behavior.next_action(mob, state, Random(0)) == WAIT


def test_passive_always_waits() -> None:
    mob = make_mob(Position(2, 1), PassiveBehavior())
    state = make_state(make_player(Position(1, 1)), [mob])
    assert mob.behavior.next_action(mob, state, Random(0)) == WAIT


def test_coward_steps_away_from_close_player() -> None:
    mob = make_mob(Position(3, 3), CowardBehavior(safe_distance=5))
    state = make_state(make_player(Position(2, 3)), [mob])
    action = mob.behavior.next_action(mob, state, Random(0))
    assert isinstance(action, MoveAction)
    assert mob.pos.shifted(action.direction).manhattan(state.player.pos) == 2


def test_coward_stays_when_far_enough() -> None:
    mob = make_mob(Position(9, 5), CowardBehavior(safe_distance=3))
    state = make_state(make_player(Position(1, 1)), [mob])
    assert mob.behavior.next_action(mob, state, Random(0)) == WAIT


def test_coward_waits_when_cornered() -> None:
    mob = make_mob(Position(1, 1), CowardBehavior())
    state = make_state(make_player(Position(2, 2)), [mob])
    assert mob.behavior.next_action(mob, state, Random(0)) == WAIT


def test_confusion_wraps_and_expires() -> None:
    inner = AggressiveBehavior()
    mob = make_mob(Position(5, 3), inner)
    mob.confuse(2)
    assert mob.is_confused
    mob.behavior = mob.behavior.advance()
    assert mob.is_confused
    mob.behavior = mob.behavior.advance()
    assert not mob.is_confused
    assert mob.behavior is inner


def test_repeated_confusion_extends_instead_of_nesting() -> None:
    inner = PassiveBehavior()
    mob = make_mob(Position(5, 3), inner)
    mob.confuse(2)
    mob.confuse(5)
    mob.confuse(1)
    assert isinstance(mob.behavior, ConfusedBehavior)
    assert mob.behavior.inner is inner
    assert mob.behavior.turns_left == 5


def test_confused_mob_waits_when_surrounded() -> None:
    mob = make_mob(Position(1, 1))
    mob.confuse(3)
    neighbours = [make_mob(Position(2, 1)), make_mob(Position(1, 2))]
    state = make_state(make_player(Position(5, 5)), [mob, *neighbours])
    assert mob.behavior.next_action(mob, state, Random(0)) == WAIT


@given(seed=st.integers(), x=st.integers(1, 9), y=st.integers(1, 5))
def test_confused_mob_steps_to_random_enterable_neighbour(seed: int, x: int, y: int) -> None:
    mob = make_mob(Position(x, y), PassiveBehavior())
    mob.confuse(3)
    state = make_state(make_player(Position(5, 3) if (x, y) != (5, 3) else Position(1, 1)), [mob])
    action = mob.behavior.next_action(mob, state, Random(seed))
    assert isinstance(action, MoveAction)
    assert state.mob_can_enter(mob.pos.shifted(action.direction))


def test_confused_mob_ignores_its_strategy() -> None:
    mob = make_mob(Position(5, 3), PassiveBehavior())
    mob.confuse(10)
    state = make_state(make_player(Position(1, 1)), [mob])
    actions = {mob.behavior.next_action(mob, state, Random(seed)) for seed in range(50)}
    assert actions == {MoveAction(d) for d in Direction}


def test_base_decorator_delegates_to_wrapped_strategy() -> None:
    mob = make_mob(Position(5, 1))
    state = make_state(make_player(Position(1, 1)), [mob])
    decorator = BehaviorDecorator(AggressiveBehavior())
    assert decorator.next_action(mob, state, Random(0)) == MoveAction(Direction.LEFT)
    assert decorator.advance() is decorator
