"""Поведение мобов: стратегии и декоратор оглушения.

Каждый моб хранит объект ``MobBehavior`` (паттерн «Стратегия») и каждый свой ход
спрашивает у него действие. Временные изменения поведения реализуются декораторами
(``BehaviorDecorator``): они оборачивают исходную стратегию и после окончания
действия возвращают её через ``advance()``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from random import Random
from typing import TYPE_CHECKING, override

from roguelike.domain.geometry import Direction
from roguelike.domain.pathfinding import first_step

if TYPE_CHECKING:
    from roguelike.domain.entities import Mob
    from roguelike.domain.state import GameState


@dataclass(frozen=True, slots=True)
class MoveAction:
    """Шаг на соседнюю клетку. Шаг в клетку игрока означает атаку."""

    direction: Direction


@dataclass(frozen=True, slots=True)
class WaitAction:
    """Пропуск хода."""


type Action = MoveAction | WaitAction

WAIT = WaitAction()


class MobBehavior(ABC):
    """Стратегия поведения моба."""

    @abstractmethod
    def next_action(self, mob: Mob, state: GameState, rng: Random) -> Action:
        """Выбирает действие моба на текущий ход."""

    def advance(self) -> MobBehavior:
        """Вызывается после каждого хода моба.

        Returns:
            Поведение на следующий ход: ``self`` или, для истёкшего декоратора,
            обёрнутая им стратегия.
        """
        return self


def can_see_player(mob: Mob, state: GameState) -> bool:
    """Видит ли моб игрока: игрок в радиусе зрения и есть прямая видимость."""
    target = state.player.pos
    dx, dy = target.x - mob.pos.x, target.y - mob.pos.y
    if dx * dx + dy * dy > mob.sight_radius * mob.sight_radius:
        return False
    return state.level.map.has_line_of_sight(mob.pos, target)


class AggressiveBehavior(MobBehavior):
    """Идёт к игроку кратчайшим путём, как только видит его, и атакует."""

    @override
    def next_action(self, mob: Mob, state: GameState, rng: Random) -> Action:
        if not can_see_player(mob, state):
            return WAIT
        direction = first_step(
            state.level.map,
            mob.pos,
            state.player.pos,
            is_blocked=lambda pos: state.level.mob_at(pos) is not None,
            max_depth=2 * mob.sight_radius,
        )
        return MoveAction(direction) if direction is not None else WAIT


class PassiveBehavior(MobBehavior):
    """Стоит на месте. Отвечает ударом, только если игрок нападёт сам."""

    @override
    def next_action(self, mob: Mob, state: GameState, rng: Random) -> Action:
        return WAIT


class CowardBehavior(MobBehavior):
    """Держится на расстоянии: увидев игрока ближе ``safe_distance``, отходит от него."""

    def __init__(self, safe_distance: int = 5) -> None:
        """Создаёт стратегию.

        Args:
            safe_distance: Расстояние (в шагах), ближе которого моб не подпускает игрока.
        """
        self.safe_distance = safe_distance

    @override
    def next_action(self, mob: Mob, state: GameState, rng: Random) -> Action:
        if not can_see_player(mob, state):
            return WAIT
        player = state.player.pos
        best_distance = mob.pos.manhattan(player)
        if best_distance >= self.safe_distance:
            return WAIT
        best: Direction | None = None
        for direction in Direction:
            target = mob.pos.shifted(direction)
            distance = target.manhattan(player)
            if distance > best_distance and state.is_free(target):
                best, best_distance = direction, distance
        return MoveAction(best) if best is not None else WAIT


class BehaviorDecorator(MobBehavior):
    """Базовый декоратор поведения: по умолчанию делегирует обёрнутой стратегии."""

    def __init__(self, inner: MobBehavior) -> None:
        """Оборачивает стратегию ``inner``."""
        self.inner = inner

    @override
    def next_action(self, mob: Mob, state: GameState, rng: Random) -> Action:
        return self.inner.next_action(mob, state, rng)

    @override
    def advance(self) -> MobBehavior:
        self.inner = self.inner.advance()
        return self


class ConfusedBehavior(BehaviorDecorator):
    """Оглушение: моб шагает на случайную соседнюю клетку.

    Действует ``turns_left`` ходов моба, затем возвращается исходное поведение.
    Если случайный шаг ведёт в клетку игрока, моб атакует.
    """

    def __init__(self, inner: MobBehavior, turns: int) -> None:
        """Оборачивает ``inner`` на ``turns`` ходов."""
        if turns <= 0:
            raise ValueError("длительность оглушения должна быть положительной")
        super().__init__(inner)
        self.turns_left = turns

    @override
    def next_action(self, mob: Mob, state: GameState, rng: Random) -> Action:
        options = [d for d in Direction if state.mob_can_enter(mob.pos.shifted(d))]
        return MoveAction(rng.choice(options)) if options else WAIT

    @override
    def advance(self) -> MobBehavior:
        super().advance()
        self.turns_left -= 1
        return self.inner if self.turns_left <= 0 else self
