"""Команды игрока."""

from dataclasses import dataclass
from random import Random
from typing import Protocol

from roguelike.domain.geometry import Direction
from roguelike.domain.state import GameState, MoveOutcome


@dataclass(frozen=True, slots=True)
class CommandResult:
    """Результат команды.

    Attributes:
        spent_turn: Потрачен ли ход; если да, контроллер продвигает мир.
    """

    spent_turn: bool


class Command(Protocol):
    """Действие игрока над состоянием игры."""

    def execute(self, state: GameState, rng: Random) -> CommandResult:
        """Выполняет действие и сообщает, потрачен ли ход."""
        ...


@dataclass(frozen=True, slots=True)
class MoveCommand:
    """Шаг в направлении. Шаг в клетку моба — атака."""

    direction: Direction

    def execute(self, state: GameState, rng: Random) -> CommandResult:
        """Шагает или атакует; упор в стену хода не тратит."""
        outcome = state.move(state.player, self.direction, rng)
        if outcome is MoveOutcome.BLOCKED:
            state.log.append("Туда не пройти.")
            return CommandResult(spent_turn=False)
        return CommandResult(spent_turn=True)


@dataclass(frozen=True, slots=True)
class WaitCommand:
    """Пропуск хода."""

    def execute(self, state: GameState, rng: Random) -> CommandResult:
        """Тратит ход, ничего не делая."""
        return CommandResult(spent_turn=True)
