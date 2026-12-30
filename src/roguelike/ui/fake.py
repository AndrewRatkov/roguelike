"""Интерфейс без терминала для тестов."""

from collections.abc import Iterable

from roguelike.controller.commands import QUIT, Command
from roguelike.ui.view import GameView


class FakeUserInterface:
    """Отдаёт команды из заранее заданного списка и запоминает всё показанное.

    Когда команды заканчиваются, возвращает команду выхода.
    """

    def __init__(self, commands: Iterable[Command]) -> None:
        """Создаёт интерфейс со сценарием команд."""
        self._commands = iter(commands)
        self.rendered: list[GameView] = []
        self.screens: list[list[str]] = []

    def read_command(self) -> Command:
        """Следующая команда сценария."""
        return next(self._commands, QUIT)

    def render(self, view: GameView) -> None:
        """Запоминает представление."""
        self.rendered.append(view)

    def show_screen(self, lines: list[str]) -> None:
        """Запоминает текстовый экран."""
        self.screens.append(lines)
