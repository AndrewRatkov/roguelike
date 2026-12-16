"""Интерфейс без терминала для тестов."""

from collections.abc import Iterable

from roguelike.controller.commands import Command, QuitCommand
from roguelike.ui.view import GameView


class FakeUserInterface:
    """Отдаёт команды из заранее заданного списка и запоминает всё показанное.

    Когда команды заканчиваются, возвращает ``QuitCommand``.
    """

    def __init__(self, commands: Iterable[Command | QuitCommand]) -> None:
        """Создаёт интерфейс со сценарием команд."""
        self._commands = iter(commands)
        self.rendered: list[GameView] = []
        self.screens: list[list[str]] = []

    def read_command(self) -> Command | QuitCommand:
        """Следующая команда сценария."""
        return next(self._commands, QuitCommand())

    def render(self, view: GameView) -> None:
        """Запоминает представление."""
        self.rendered.append(view)

    def show_screen(self, lines: list[str]) -> None:
        """Запоминает текстовый экран."""
        self.screens.append(lines)
