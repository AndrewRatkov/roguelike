"""GameView — всё, что нужно интерфейсу для отрисовки.

Это простые данные без ссылок на модель: интерфейс не видит ``GameState`` и не
может изменить игру иначе, чем вернув команду. Строит ``GameView`` контроллер
(``controller/presenter.py``).
"""

from dataclasses import dataclass
from enum import Enum, auto


class CellKind(Enum):
    """Как отображать клетку."""

    HIDDEN = auto()
    REMEMBERED = auto()
    VISIBLE = auto()
    PLAYER = auto()
    MOB = auto()
    CONFUSED_MOB = auto()
    PANICKED_MOB = auto()
    OBJECT = auto()


@dataclass(frozen=True, slots=True)
class ViewCell:
    """Символ клетки и способ его отображения."""

    char: str
    kind: CellKind


@dataclass(frozen=True, slots=True)
class GameView:
    """Снимок состояния для отрисовки.

    Attributes:
        cells: Клетки карты по строкам.
        status: Строка характеристик.
        messages: Последние сообщения журнала.
    """

    cells: list[list[ViewCell]]
    status: str
    messages: list[str]
