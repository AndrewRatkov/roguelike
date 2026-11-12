"""Построение тестовых состояний."""

from collections.abc import Sequence

from roguelike.domain.behaviors import MobBehavior, PassiveBehavior
from roguelike.domain.entities import Mob, Player
from roguelike.domain.game_map import GameMap
from roguelike.domain.geometry import Position
from roguelike.domain.state import GameState, Level

ROOM = [
    "###########",
    "#.........#",
    "#.........#",
    "#.........#",
    "#.........#",
    "#.........#",
    "###########",
]


START = Position(1, 1)


def make_player(
    pos: Position = START,
    *,
    max_hp: int = 20,
    attack: int = 3,
    defense: int = 1,
    confuse_chance: float = 0.0,
    confuse_turns: int = 3,
) -> Player:
    return Player(
        name="Шахтёр",
        pos=pos,
        max_hp=max_hp,
        attack=attack,
        defense=defense,
        confuse_chance=confuse_chance,
        confuse_turns=confuse_turns,
    )


def make_mob(
    pos: Position,
    behavior: MobBehavior | None = None,
    *,
    name: str = "Крыса",
    max_hp: int = 5,
    attack: int = 2,
    defense: int = 0,
    speed: int = 100,
    xp_reward: int = 3,
    sight_radius: int = 8,
) -> Mob:
    return Mob(
        name=name,
        pos=pos,
        max_hp=max_hp,
        attack=attack,
        defense=defense,
        speed=speed,
        kind_id="test",
        symbol="r",
        behavior=behavior if behavior is not None else PassiveBehavior(),
        xp_reward=xp_reward,
        sight_radius=sight_radius,
    )


def make_state(
    player: Player | None = None,
    mobs: Sequence[Mob] = (),
    rows: Sequence[str] = ROOM,
) -> GameState:
    level = Level(GameMap.from_rows(rows))
    for mob in mobs:
        level.add_mob(mob)
    return GameState(player=player if player is not None else make_player(), level=level)
