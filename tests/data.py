"""Пути к данным игры для тестов."""

from pathlib import Path

from roguelike.content.factories import FantasyMobFactory, PrototypeMobFactory, SciFiMobFactory

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
CONTENT_DIR = DATA_DIR / "content"
LEVELS_DIR = DATA_DIR / "levels"


def fantasy() -> PrototypeMobFactory:
    return FantasyMobFactory.load(CONTENT_DIR)


def scifi() -> PrototypeMobFactory:
    return SciFiMobFactory.load(CONTENT_DIR)
