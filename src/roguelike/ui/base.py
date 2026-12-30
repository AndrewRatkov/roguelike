"""Протокол пользовательского интерфейса.

Интерфейс знает только команды (``controller.commands``) и снимок ``GameView``;
модель игры ему недоступна.
"""

from typing import Protocol

from roguelike.controller.commands import Command
from roguelike.ui.view import GameView


class UserInterface(Protocol):
    """Ввод команд и отображение состояния игры."""

    def read_command(self) -> Command:
        """Ждёт ввода и возвращает команду."""
        ...

    def render(self, view: GameView) -> None:
        """Отображает состояние игры."""
        ...

    def show_screen(self, lines: list[str]) -> None:
        """Показывает текстовый экран (итоги забега) и ждёт нажатия клавиши."""
        ...
