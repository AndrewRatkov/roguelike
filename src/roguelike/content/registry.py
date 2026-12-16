"""Реестр контента."""

from pathlib import Path
from random import Random

from roguelike.content.mobs import ContentError, MobKind, load_mob_kinds


class ContentRegistry:
    """Виды предметов и мобов, загруженные из ``data/content``."""

    def __init__(self, mob_kinds: dict[str, MobKind]) -> None:
        """Создаёт реестр из готовых описаний."""
        self.mob_kinds = mob_kinds

    @classmethod
    def load(cls, directory: Path) -> "ContentRegistry":
        """Загружает все файлы контента из каталога.

        Raises:
            ContentError: Файл отсутствует или некорректен.
        """
        mobs_file = directory / "mobs.toml"
        if not mobs_file.is_file():
            raise ContentError(f"не найден файл {mobs_file}")
        return cls(load_mob_kinds(mobs_file))

    def mob_kind(self, kind_id: str) -> MobKind:
        """Вид моба по идентификатору.

        Raises:
            KeyError: Вид не найден.
        """
        return self.mob_kinds[kind_id]

    def random_mob_kind(self, depth: int, rng: Random) -> MobKind:
        """Случайный вид моба, доступный на глубине ``depth``, с учётом весов.

        Raises:
            LookupError: На этой глубине нет доступных видов.
        """
        available = [kind for kind in self.mob_kinds.values() if kind.min_depth <= depth]
        if not available:
            raise LookupError(f"нет мобов для глубины {depth}")
        return rng.choices(available, weights=[kind.weight for kind in available])[0]
