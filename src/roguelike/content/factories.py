"""Фабрики мобов разных стилей (паттерн «Абстрактная фабрика»).

``MobFactory`` объявляет семейство продуктов — мобов четырёх ролей. Каждая
конкретная фабрика создаёт согласованное семейство одного стиля: фэнтезийные
или научно-фантастические мобы. Строитель уровней (``LevelBuilder``) получает
фабрику параметром и не знает, мобов какого стиля он расставляет.

Мобы создаются клонированием эталонов (паттерн «Прототип»): фабрика хранит по
прототипу на вид, а характеристики видов читает из файла стиля в ``data/content``.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from random import Random
from typing import ClassVar

from roguelike.content.mobs import MobKind, Role, StyleContent, load_style
from roguelike.domain.entities import Mob
from roguelike.domain.geometry import Position


class NoMobForRoleError(LookupError):
    """У стиля нет мобов этой роли на этой глубине."""


class MobFactory(ABC):
    """Абстрактная фабрика: создаёт мобов одного стиля для каждой роли."""

    @property
    @abstractmethod
    def title(self) -> str:
        """Название стиля для игрока."""

    @abstractmethod
    def create_aggressive(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Моб, нападающий на игрока, как только увидит его."""

    @abstractmethod
    def create_passive(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Моб, стоящий на месте."""

    @abstractmethod
    def create_coward(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Моб, держащийся на расстоянии от игрока."""

    @abstractmethod
    def create_replicating(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Моб, порождающий свои копии."""

    @abstractmethod
    def available_roles(self, depth: int) -> set[Role]:
        """Роли, для которых у стиля есть мобы на глубине ``depth``."""

    def create(self, role: Role, pos: Position, depth: int, rng: Random) -> Mob:
        """Создаёт моба роли ``role`` (выбирает нужный метод фабрики).

        Raises:
            NoMobForRoleError: На этой глубине у стиля нет мобов этой роли.
        """
        match role:
            case Role.AGGRESSIVE:
                return self.create_aggressive(pos, depth, rng)
            case Role.PASSIVE:
                return self.create_passive(pos, depth, rng)
            case Role.COWARD:
                return self.create_coward(pos, depth, rng)
            case Role.REPLICATING:
                return self.create_replicating(pos, depth, rng)


class PrototypeMobFactory(MobFactory):
    """Общая реализация фабрики: прототипы видов из файла стиля.

    Для каждой роли выбирается случайный вид, доступный на глубине (с учётом
    весов), и его прототип клонируется в нужную клетку.
    """

    STYLE_FILE: ClassVar[str]
    """Имя файла стиля в каталоге контента; задаётся конкретной фабрикой."""

    def __init__(self, content: StyleContent) -> None:
        """Создаёт фабрику из содержимого файла стиля."""
        self._title = content.title
        self._prototypes: dict[Role, list[tuple[MobKind, Mob]]] = {role: [] for role in Role}
        for kind in content.kinds.values():
            self._prototypes[kind.role].append((kind, kind.make_prototype()))

    @classmethod
    def load(cls, content_dir: Path) -> "PrototypeMobFactory":
        """Загружает фабрику из ``content_dir / STYLE_FILE``.

        Raises:
            ContentError: Файл отсутствует или некорректен.
        """
        return cls(load_style(content_dir / cls.STYLE_FILE))

    @property
    def title(self) -> str:
        """Название стиля из файла."""
        return self._title

    def create_aggressive(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Клон случайного агрессивного вида."""
        return self._spawn(Role.AGGRESSIVE, pos, depth, rng)

    def create_passive(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Клон случайного пассивного вида."""
        return self._spawn(Role.PASSIVE, pos, depth, rng)

    def create_coward(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Клон случайного трусливого вида."""
        return self._spawn(Role.COWARD, pos, depth, rng)

    def create_replicating(self, pos: Position, depth: int, rng: Random) -> Mob:
        """Клон случайного размножающегося вида."""
        return self._spawn(Role.REPLICATING, pos, depth, rng)

    def available_roles(self, depth: int) -> set[Role]:
        """Роли, у которых есть виды с ``min_depth <= depth``."""
        return {role for role in Role if self._candidates(role, depth)}

    def _candidates(self, role: Role, depth: int) -> list[tuple[MobKind, Mob]]:
        return [(kind, proto) for kind, proto in self._prototypes[role] if kind.min_depth <= depth]

    def _spawn(self, role: Role, pos: Position, depth: int, rng: Random) -> Mob:
        candidates = self._candidates(role, depth)
        if not candidates:
            raise NoMobForRoleError(f"{self.title}: нет мобов роли {role.value} на ярусе {depth}")
        _, prototype = rng.choices(candidates, weights=[kind.weight for kind, _ in candidates])[0]
        return prototype.clone(pos)


class FantasyMobFactory(PrototypeMobFactory):
    """Фэнтези: обитатели гномьего рудника — крысы, големы, скелеты, драконы, плесень."""

    STYLE_FILE = "fantasy.toml"


class SciFiMobFactory(PrototypeMobFactory):
    """Научная фантастика: заброшенная станция — киборги, дроны, турели, нанорой."""

    STYLE_FILE = "scifi.toml"


STYLES: dict[str, type[PrototypeMobFactory]] = {
    "fantasy": FantasyMobFactory,
    "scifi": SciFiMobFactory,
}
"""Доступные стили мобов по имени (параметр ``--style``)."""
