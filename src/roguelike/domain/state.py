"""Состояние игрового сеанса и правила перемещения."""

from dataclasses import dataclass, field
from enum import Enum, auto
from random import Random

from roguelike.domain.behaviors import Action, MoveAction
from roguelike.domain.combat import exchange_blows
from roguelike.domain.entities import Entity, Mob, Player
from roguelike.domain.game_map import GameMap
from roguelike.domain.geometry import Direction, Position


class RunStatus(Enum):
    """Состояние забега."""

    IN_PROGRESS = auto()
    DEAD = auto()
    WON = auto()


class MoveOutcome(Enum):
    """Результат попытки шагнуть."""

    MOVED = auto()
    ATTACKED = auto()
    BLOCKED = auto()


@dataclass(eq=False)
class Level:
    """Уровень: карта и мобы на ней."""

    map: GameMap
    mobs: list[Mob] = field(default_factory=list)
    depth: int = 1

    def mob_at(self, pos: Position) -> Mob | None:
        """Моб в клетке или ``None``."""
        return next((mob for mob in self.mobs if mob.pos == pos), None)

    def add_mob(self, mob: Mob) -> None:
        """Размещает моба на свободной проходимой клетке.

        Raises:
            ValueError: Клетка непроходима или занята другим мобом.
        """
        if not self.map.is_walkable(mob.pos):
            raise ValueError(f"клетка {mob.pos} непроходима")
        if self.mob_at(mob.pos) is not None:
            raise ValueError(f"клетка {mob.pos} уже занята")
        self.mobs.append(mob)

    def remove_mob(self, mob: Mob) -> None:
        """Убирает моба с уровня."""
        self.mobs.remove(mob)


@dataclass(eq=False)
class GameState:
    """Состояние забега: игрок, текущий уровень и журнал сообщений."""

    player: Player
    level: Level
    status: RunStatus = RunStatus.IN_PROGRESS
    log: list[str] = field(default_factory=list)

    def entity_at(self, pos: Position) -> Entity | None:
        """Существо в клетке (игрок или моб) или ``None``."""
        if self.player.pos == pos:
            return self.player
        return self.level.mob_at(pos)

    def is_free(self, pos: Position) -> bool:
        """Клетка проходима и никем не занята."""
        return self.level.map.is_walkable(pos) and self.entity_at(pos) is None

    def mob_can_enter(self, pos: Position) -> bool:
        """Может ли моб шагнуть в клетку: она проходима и в ней нет другого моба.

        Клетка игрока допустима: шаг в неё означает атаку.
        """
        return self.level.map.is_walkable(pos) and self.level.mob_at(pos) is None

    def move(self, actor: Entity, direction: Direction, rng: Random) -> MoveOutcome:
        """Пытается переместить существо на соседнюю клетку.

        Если клетка занята противником, вместо перемещения происходит стычка.
        Мобы друг друга не атакуют: занятая мобом клетка для другого моба — препятствие.
        """
        target = actor.pos.shifted(direction)
        if not self.level.map.is_walkable(target):
            return MoveOutcome.BLOCKED
        other = self.entity_at(target)
        if other is None:
            actor.pos = target
            return MoveOutcome.MOVED
        if isinstance(actor, Mob) and isinstance(other, Mob):
            return MoveOutcome.BLOCKED
        self._fight(actor, other, rng)
        return MoveOutcome.ATTACKED

    def perform(self, mob: Mob, action: Action, rng: Random) -> None:
        """Выполняет действие, выбранное мобом."""
        if isinstance(action, MoveAction):
            self.move(mob, action.direction, rng)

    def _fight(self, attacker: Entity, defender: Entity, rng: Random) -> None:
        report = exchange_blows(attacker, defender, rng)
        self.log.extend(report.messages)
        for dead in report.killed:
            self._on_death(dead)

    def _on_death(self, entity: Entity) -> None:
        if entity is self.player:
            self.status = RunStatus.DEAD
            self.log.append("Вы погибли.")
            return
        if isinstance(entity, Mob):
            self.level.remove_mob(entity)
            gained = self.player.gain_xp(entity.xp_reward)
            self.log.append(f"Получено опыта: {entity.xp_reward}")
            if gained:
                self.log.append(f"Новый уровень: {self.player.level}!")
