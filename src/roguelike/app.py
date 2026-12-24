"""Точка входа: сборка зависимостей и запуск игры."""

import argparse
import curses
import locale
import random
import sys
from collections.abc import Sequence
from pathlib import Path

from roguelike import __version__
from roguelike.content.factories import STYLES, MobFactory
from roguelike.content.mobs import ContentError
from roguelike.controller.game import GameController
from roguelike.generation.campaign import Campaign, CampaignError
from roguelike.generation.level_file import LevelFileError, load_level_file
from roguelike.ui.curses_ui import CursesUserInterface

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
"""Каталог данных в репозитории (при запуске через ``uv run`` из исходников)."""


def build_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="roguelike",
        description="Консольный roguelike: спуск за Каменной Печатью.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--seed", type=int, default=None, help="seed генератора случайных чисел")
    parser.add_argument(
        "--style",
        choices=sorted(STYLES),
        default="fantasy",
        help="стиль мобов (по умолчанию fantasy)",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="каталог данных: content/ со стилями мобов и levels/ с кампанией",
    )
    return parser


def load_game_data(data_dir: Path, style: str) -> tuple[MobFactory, Campaign]:
    """Загружает фабрику мобов стиля и кампанию; уровни из файлов проверяются сразу.

    Raises:
        ContentError, CampaignError, LevelFileError: Данные некорректны.
    """
    factory = STYLES[style].load(data_dir / "content")
    campaign = Campaign.load(data_dir / "levels" / "campaign.toml")
    for depth, path in campaign.files.items():
        load_level_file(path, final=depth == campaign.depths)
    return factory, campaign


def main(argv: Sequence[str] | None = None) -> int:
    """Разбирает аргументы и запускает игру.

    Args:
        argv: Аргументы командной строки без имени программы. ``None`` — взять из ``sys.argv``.

    Returns:
        Код завершения процесса.
    """
    args = build_parser().parse_args(argv)
    try:
        factory, campaign = load_game_data(args.data, args.style)
    except (ContentError, CampaignError, LevelFileError) as error:
        print(f"Ошибка данных игры: {error}", file=sys.stderr)
        return 2
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("Игре нужен интерактивный терминал.", file=sys.stderr)
        return 1

    seed = args.seed if args.seed is not None else random.randrange(2**32)
    locale.setlocale(locale.LC_ALL, "")

    def play(screen: "curses.window") -> None:
        ui = CursesUserInterface(screen)
        GameController(ui, factory, campaign, random.Random(seed)).run()

    curses.wrapper(play)
    print(f"Seed забега: {seed}")
    return 0
