"""Точка входа: сборка зависимостей и запуск игры."""

import argparse
import curses
import locale
import random
import sys
from collections.abc import Sequence
from pathlib import Path

from roguelike import __version__
from roguelike.content.mobs import ContentError
from roguelike.content.registry import ContentRegistry
from roguelike.controller.game import GameController
from roguelike.generation.rooms import RoomsLevelGenerator
from roguelike.ui.curses_ui import CursesUserInterface

DEFAULT_CONTENT_DIR = Path(__file__).resolve().parents[2] / "data" / "content"
"""Каталог контента в репозитории (при запуске через ``uv run`` из исходников)."""


def build_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="roguelike",
        description="Консольный roguelike: спуск за Каменной Печатью.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--seed", type=int, default=None, help="seed генератора случайных чисел")
    parser.add_argument(
        "--content",
        type=Path,
        default=DEFAULT_CONTENT_DIR,
        help="каталог с файлами контента (mobs.toml)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Разбирает аргументы и запускает игру.

    Args:
        argv: Аргументы командной строки без имени программы. ``None`` — взять из ``sys.argv``.

    Returns:
        Код завершения процесса.
    """
    args = build_parser().parse_args(argv)
    try:
        registry = ContentRegistry.load(args.content)
    except ContentError as error:
        print(f"Ошибка контента: {error}", file=sys.stderr)
        return 2
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("Игре нужен интерактивный терминал.", file=sys.stderr)
        return 1

    seed = args.seed if args.seed is not None else random.randrange(2**32)
    locale.setlocale(locale.LC_ALL, "")

    def play(screen: "curses.window") -> None:
        controller = GameController(
            CursesUserInterface(screen), RoomsLevelGenerator(registry), random.Random(seed)
        )
        controller.run()

    curses.wrapper(play)
    print(f"Seed забега: {seed}")
    return 0
