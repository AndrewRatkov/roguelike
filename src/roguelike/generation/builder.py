"""Строитель уровней (паттерн «Строитель»).

Параметры задаются цепочкой вызовов, уровень создаётся методом ``build()``::

    level = (
        LevelBuilder(rng)
        .generated()                 # или .from_file(path)
        .size(60, 18)
        .depth(3)
        .mob_factory(FantasyMobFactory.load(content_dir))
        .build()
    )

Все параметры проверяются в ``build()``, когда известны все сразу.
"""

from enum import Enum, auto
from pathlib import Path
from random import Random
from typing import Self

from roguelike.content.factories import MobFactory
from roguelike.content.mobs import Role
from roguelike.domain.state import Level
from roguelike.generation.layout import LevelLayout
from roguelike.generation.level_file import load_level_file
from roguelike.generation.rooms import RoomsLayoutGenerator

DEFAULT_SIZE = (60, 18)
"""Размер сгенерированной карты по умолчанию: помещается в терминал 80x24."""

MIN_SIZE = (20, 10)
"""Минимальный размер сгенерированной карты."""

ROLE_WEIGHTS = {Role.AGGRESSIVE: 5, Role.PASSIVE: 2, Role.COWARD: 2, Role.REPLICATING: 1}
"""Относительная частота ролей среди мобов сгенерированного уровня."""

MAX_REPLICATING_PER_LEVEL = 1
"""Сколько исходных размножающихся мобов ставить на сгенерированный уровень."""


class BuilderError(ValueError):
    """Строитель настроен некорректно."""


class _Source(Enum):
    GENERATED = auto()
    FILE = auto()


class LevelBuilder:
    """Собирает уровень: карту (из файла или процедурно) и мобов выбранной фабрики."""

    def __init__(self, rng: Random) -> None:
        """Создаёт строитель с источником случайности ``rng``."""
        self._rng = rng
        self._source: _Source | None = None
        self._path: Path | None = None
        self._size: tuple[int, int] | None = None
        self._depth = 1
        self._final = False
        self._factory: MobFactory | None = None

    def generated(self) -> Self:
        """Сгенерировать карту процедурно."""
        self._source, self._path = _Source.GENERATED, None
        return self

    def from_file(self, path: Path) -> Self:
        """Загрузить карту из файла уровня (формат — в ``generation/level_file.py``)."""
        self._source, self._path = _Source.FILE, path
        return self

    def size(self, width: int, height: int) -> Self:
        """Желаемый размер карты.

        Для сгенерированной карты задаёт размер. Для карты из файла — проверка:
        если размер файла другой, ``build()`` сообщит об ошибке.
        """
        self._size = (width, height)
        return self

    def depth(self, depth: int) -> Self:
        """Номер яруса: влияет на число мобов и доступные виды."""
        self._depth = depth
        return self

    def final(self, final: bool = True) -> Self:
        """Последний ярус: вместо выхода и руны — Каменная Печать."""
        self._final = final
        return self

    def mob_factory(self, factory: MobFactory) -> Self:
        """Фабрика, задающая стиль мобов."""
        self._factory = factory
        return self

    def build(self) -> Level:
        """Создаёт уровень по заданным параметрам.

        Raises:
            BuilderError: Не выбран источник или фабрика, неверные размер или глубина,
                в стиле нет мобов роли, указанной в файле уровня.
            LevelFileError: Файл уровня некорректен.
        """
        if self._source is None:
            raise BuilderError("не выбран источник карты: generated() или from_file()")
        if self._factory is None:
            raise BuilderError("не задана фабрика мобов: mob_factory()")
        if self._depth < 1:
            raise BuilderError("номер яруса должен быть положительным")
        layout = self._load() if self._source is _Source.FILE else self._generate()
        level = Level(
            layout.map,
            depth=self._depth,
            start=layout.start,
            rune=layout.rune,
            seal=layout.seal,
            name=layout.name,
        )
        self._populate(level, layout, self._factory)
        return level

    @staticmethod
    def mob_count(depth: int) -> int:
        """Число мобов на сгенерированном ярусе."""
        return 3 + 2 * depth

    def _load(self) -> LevelLayout:
        assert self._path is not None
        layout = load_level_file(self._path, self._final)
        actual = (layout.map.width, layout.map.height)
        if self._size is not None and self._size != actual:
            raise BuilderError(
                f"размер карты в {self._path} {actual[0]}x{actual[1]}, "
                f"а запрошен {self._size[0]}x{self._size[1]}"
            )
        return layout

    def _generate(self) -> LevelLayout:
        width, height = self._size or DEFAULT_SIZE
        if width < MIN_SIZE[0] or height < MIN_SIZE[1]:
            raise BuilderError(f"карта должна быть не меньше {MIN_SIZE[0]}x{MIN_SIZE[1]}")
        generator = RoomsLayoutGenerator(width, height)
        return generator.generate(self._rng, self._final, self.mob_count(self._depth))

    def _populate(self, level: Level, layout: LevelLayout, factory: MobFactory) -> None:
        available = factory.available_roles(self._depth)
        replicating_left = MAX_REPLICATING_PER_LEVEL
        for pos, role in layout.mob_spots:
            if role is None:
                options = [r for r in ROLE_WEIGHTS if r in available]
                if replicating_left <= 0 and Role.REPLICATING in options:
                    options.remove(Role.REPLICATING)
                role = self._rng.choices(options, weights=[ROLE_WEIGHTS[r] for r in options])[0]
                replicating_left -= role is Role.REPLICATING
            elif role not in available:
                raise BuilderError(
                    f"в стиле «{factory.title}» нет мобов роли {role.value} на ярусе {self._depth}"
                )
            level.add_mob(factory.create(role, pos, self._depth, self._rng))
