"""Состояния моба (паттерн «Состояние»).

Поведение моба определяется его состоянием. Состояние выбирает стратегию
(``MobBehavior``), которой моб пользуется, и само решает, когда перейти в другое:

- «всё ок» (``CalmState``) — моб действует по своей исходной стратегии;
- «паника» (``PanicState``) — здоровье упало ниже порога, стратегия заменяется
  на трусливую; трусливый от природы моб ведёт себя как прежде.

Переход проверяется при каждом изменении здоровья моба (``Mob.take_damage``,
``Mob.heal``).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar, override

from roguelike.domain.behaviors import CowardBehavior, MobBehavior

if TYPE_CHECKING:
    from roguelike.domain.entities import Mob


class MobState(ABC):
    """Состояние моба."""

    title: ClassVar[str]
    """Название состояния для сообщений и отладки."""

    @abstractmethod
    def strategy(self, mob: Mob) -> MobBehavior:
        """Стратегия, которой моб пользуется в этом состоянии."""

    @abstractmethod
    def next_state(self, mob: Mob) -> MobState:
        """Состояние после изменения здоровья: ``self`` или новое."""


class CalmState(MobState):
    """«Всё ок»: исходная стратегия моба."""

    title = "всё ок"

    @override
    def strategy(self, mob: Mob) -> MobBehavior:
        return mob.base_behavior

    @override
    def next_state(self, mob: Mob) -> MobState:
        return PanicState() if mob.hp < mob.panic_hp else self


class PanicState(MobState):
    """«Паника»: моб держится на расстоянии от игрока, пока не восстановит здоровье."""

    title = "паника"

    def __init__(self) -> None:
        """Создаёт состояние с собственным экземпляром трусливой стратегии."""
        self._coward = CowardBehavior()

    @override
    def strategy(self, mob: Mob) -> MobBehavior:
        if isinstance(mob.base_behavior, CowardBehavior):
            return mob.base_behavior
        return self._coward

    @override
    def next_state(self, mob: Mob) -> MobState:
        return CalmState() if mob.hp > mob.panic_hp else self
