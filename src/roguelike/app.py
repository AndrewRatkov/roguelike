"""Точка входа: сборка зависимостей и запуск игры."""

import argparse
from collections.abc import Sequence

from roguelike import __version__


def build_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="roguelike",
        description="Консольный roguelike: спуск за Каменной Печатью.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--seed", type=int, default=None, help="seed генератора случайных чисел")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Разбирает аргументы и запускает игру.

    Args:
        argv: Аргументы командной строки без имени программы. ``None`` — взять из ``sys.argv``.

    Returns:
        Код завершения процесса.
    """
    build_parser().parse_args(argv)
    # Сборка GameController и запуск игрового цикла появятся вместе с реализацией.
    print("Игра ещё в разработке.")
    return 0
