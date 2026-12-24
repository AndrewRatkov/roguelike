"""Прототип: клонирование мобов и размножение."""

from random import Random

from roguelike.controller.scheduler import TurnScheduler
from roguelike.domain.behaviors import (
    WAIT,
    AggressiveBehavior,
    CowardBehavior,
    ReplicateAction,
    ReplicatingBehavior,
)
from roguelike.domain.geometry import Direction, Position
from roguelike.domain.state import Level
from tests.factories import make_mob, make_player, make_state


def test_clone_copies_stats_but_not_identity() -> None:
    original = make_mob(Position(2, 2), CowardBehavior(safe_distance=7), max_hp=9, attack=4)
    original.take_damage(5)
    original.energy = 80
    copy = original.clone(Position(3, 3))
    assert copy is not original
    assert (copy.pos, copy.max_hp, copy.hp, copy.attack, copy.energy) == (
        Position(3, 3),
        9,
        9,
        4,
        0,
    )
    assert isinstance(copy.behavior, CowardBehavior)
    assert copy.behavior is not original.behavior
    assert copy.behavior.safe_distance == 7
    assert copy.xp_reward == original.xp_reward and not copy.replica


def test_clone_drops_confusion() -> None:
    original = make_mob(Position(2, 2), AggressiveBehavior())
    original.confuse(5)
    copy = original.clone(Position(3, 3))
    assert original.is_confused
    assert not copy.is_confused
    assert isinstance(copy.behavior, AggressiveBehavior)


def test_replica_gives_no_xp() -> None:
    copy = make_mob(Position(1, 1), xp_reward=5).clone(Position(2, 2), replica=True)
    assert copy.replica and copy.xp_reward == 0


def test_replicating_mob_spawns_copy_in_free_neighbour() -> None:
    mold = make_mob(Position(5, 3), ReplicatingBehavior(chance=1.0))
    state = make_state(make_player(Position(1, 1)), [mold])
    action = mold.behavior.next_action(mold, state, Random(0))
    assert isinstance(action, ReplicateAction)
    state.perform(mold, action, Random(0))
    assert len(state.level.mobs) == 2
    copy = state.level.mobs[1]
    assert copy.replica and copy.pos.manhattan(mold.pos) == 1
    assert isinstance(copy.behavior, ReplicatingBehavior)


def test_replication_never_with_zero_chance() -> None:
    mold = make_mob(Position(5, 3), ReplicatingBehavior(chance=0.0))
    state = make_state(make_player(Position(1, 1)), [mold])
    assert all(mold.behavior.next_action(mold, state, Random(s)) == WAIT for s in range(50))


def test_replication_waits_when_surrounded() -> None:
    mold = make_mob(Position(1, 1), ReplicatingBehavior(chance=1.0))
    others = [make_mob(Position(2, 1)), make_mob(Position(1, 2))]
    state = make_state(make_player(Position(9, 5)), [mold, *others])
    assert mold.behavior.next_action(mold, state, Random(0)) == WAIT


def test_population_capped() -> None:
    mold = make_mob(Position(5, 3), ReplicatingBehavior(chance=1.0))
    state = make_state(make_player(Position(1, 1)), [mold])
    state.player.energy = 100
    scheduler = TurnScheduler()
    for _ in range(60):
        scheduler.advance(state, Random(0))
    replicas = [mob for mob in state.level.mobs if mob.replica]
    assert len(replicas) == Level.MAX_REPLICAS


def test_newborn_copy_does_not_replicate_in_same_turn() -> None:
    mold = make_mob(Position(5, 3), ReplicatingBehavior(chance=1.0))
    state = make_state(make_player(Position(1, 1)), [mold])
    state.player.energy = 100
    TurnScheduler().advance(state, Random(0))
    assert len(state.level.mobs) == 2


def test_stale_replicate_action_ignored_when_cell_taken() -> None:
    mold = make_mob(Position(5, 3), ReplicatingBehavior(chance=1.0))
    blocker = make_mob(Position(6, 3))
    state = make_state(make_player(Position(1, 1)), [mold, blocker])
    state.perform(mold, ReplicateAction(Direction.RIGHT), Random(0))
    assert len(state.level.mobs) == 2
