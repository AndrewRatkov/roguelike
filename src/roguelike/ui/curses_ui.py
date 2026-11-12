"""Консольный интерфейс на ``curses``."""

import contextlib
import curses

from roguelike.controller.commands import (
    Command,
    MoveCommand,
    PickUpCommand,
    QuitCommand,
    WaitCommand,
)
from roguelike.domain.geometry import Direction
from roguelike.ui.view import CellKind, GameView

HELP_LINE = "Движение: стрелки/WASD/hjkl  g: подобрать  .: ждать  q: выход"

_MOVES: dict[str | int, Direction] = {
    curses.KEY_UP: Direction.UP,
    curses.KEY_DOWN: Direction.DOWN,
    curses.KEY_LEFT: Direction.LEFT,
    curses.KEY_RIGHT: Direction.RIGHT,
}
# Латинская и русская раскладки: w/ц, s/ы, a/ф, d/в, k/л, j/о, h/р, l/д.
for _keys, _direction in (
    ("wцkл", Direction.UP),
    ("sыjо", Direction.DOWN),
    ("aфhр", Direction.LEFT),
    ("dвlд", Direction.RIGHT),
):
    for _key in _keys:
        _MOVES[_key] = _direction
        _MOVES[_key.upper()] = _direction

_OTHER: dict[str | int, Command | QuitCommand] = {
    "g": PickUpCommand(),
    "п": PickUpCommand(),
    ".": WaitCommand(),
    "ю": WaitCommand(),
    "q": QuitCommand(),
    "й": QuitCommand(),
}

_COLORS = {
    CellKind.VISIBLE: curses.COLOR_WHITE,
    CellKind.PLAYER: curses.COLOR_YELLOW,
    CellKind.MOB: curses.COLOR_RED,
    CellKind.CONFUSED_MOB: curses.COLOR_MAGENTA,
    CellKind.OBJECT: curses.COLOR_CYAN,
    CellKind.REMEMBERED: curses.COLOR_BLUE,
}


class CursesUserInterface:
    """Отрисовка карты, характеристик и журнала в терминале."""

    def __init__(self, screen: "curses.window") -> None:
        """Настраивает терминал: скрывает курсор, включает цвета."""
        self._screen = screen
        self._pairs: dict[CellKind, int] = {}
        curses.curs_set(0)
        screen.keypad(True)
        if curses.has_colors():
            curses.start_color()
            curses.use_default_colors()
            for index, (kind, color) in enumerate(_COLORS.items(), start=1):
                curses.init_pair(index, color, -1)
                self._pairs[kind] = index

    def read_command(self) -> Command | QuitCommand:
        """Ждёт известную клавишу и возвращает команду."""
        while True:
            key = self._screen.get_wch()
            if key in _MOVES:
                return MoveCommand(_MOVES[key])
            if key in _OTHER:
                return _OTHER[key]

    def render(self, view: GameView) -> None:
        """Рисует карту, строку характеристик, подсказку и журнал."""
        screen = self._screen
        screen.erase()
        rows, cols = screen.getmaxyx()
        needed_rows = len(view.cells) + 3 + len(view.messages)
        needed_cols = len(view.cells[0]) if view.cells else 0
        if rows < needed_rows or cols < needed_cols + 1:
            self._put(0, 0, f"Увеличьте окно терминала до {needed_cols + 1}x{needed_rows}.")
            screen.refresh()
            return
        for y, row in enumerate(view.cells):
            for x, cell in enumerate(row):
                if cell.kind is CellKind.HIDDEN:
                    continue
                attr = curses.color_pair(self._pairs.get(cell.kind, 0))
                if cell.kind in (CellKind.PLAYER, CellKind.MOB, CellKind.CONFUSED_MOB):
                    attr |= curses.A_BOLD
                if cell.kind is CellKind.REMEMBERED:
                    attr |= curses.A_DIM
                self._put(y, x, cell.char, attr)
        base = len(view.cells)
        self._put(base, 0, view.status, curses.A_BOLD)
        self._put(base + 1, 0, HELP_LINE, curses.A_DIM)
        for offset, message in enumerate(view.messages):
            self._put(base + 2 + offset, 0, message)
        screen.refresh()

    def show_screen(self, lines: list[str]) -> None:
        """Показывает текст и ждёт любую клавишу."""
        self._screen.erase()
        for y, line in enumerate([*lines, "", "Нажмите любую клавишу."]):
            self._put(y + 1, 2, line)
        self._screen.refresh()
        self._screen.get_wch()

    def _put(self, y: int, x: int, text: str, attr: int = 0) -> None:
        rows, cols = self._screen.getmaxyx()
        if y >= rows or x >= cols:
            return
        # Запись в правый нижний угол окна вызывает ошибку, хотя текст выводится.
        with contextlib.suppress(curses.error):
            self._screen.addstr(y, x, text[: cols - x - 1], attr)
