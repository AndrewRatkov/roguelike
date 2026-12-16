"""Команды игрока."""

from dataclasses import dataclass
from random import Random
from typing import Protocol

from roguelike.domain.geometry import Direction
from roguelike.domain.state import GameState, MoveOutcome, RunStatus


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
        if outcome is MoveOutcome.LOCKED:
            state.log.append("Дверь заперта: нужна руна яруса.")
            return CommandResult(spent_turn=False)
        return CommandResult(spent_turn=True)


@dataclass(frozen=True, slots=True)
class WaitCommand:
    """Пропуск хода."""

    def execute(self, state: GameState, rng: Random) -> CommandResult:
        """Тратит ход, ничего не делая."""
        return CommandResult(spent_turn=True)


@dataclass(frozen=True, slots=True)
class PickUpCommand:
    """Подобрать руну или Каменную Печать с клетки игрока."""

    def execute(self, state: GameState, rng: Random) -> CommandResult:
        """Подбирает объект; на пустой клетке ход не тратится."""
        level, pos = state.level, state.player.pos
        if level.rune == pos:
            level.rune = None
            level.key_picked = True
            state.log.append("Вы подобрали руну яруса. Дверь вниз открыта.")
            return CommandResult(spent_turn=True)
        if level.seal == pos:
            level.seal = None
            state.status = RunStatus.WON
            state.log.append("Каменная Печать у вас!")
            return CommandResult(spent_turn=True)
        state.log.append("Здесь ничего нет.")
        return CommandResult(spent_turn=False)


@dataclass(frozen=True, slots=True)
class QuitCommand:
    """Выйти из забега. Обрабатывается контроллером, а не моделью."""
