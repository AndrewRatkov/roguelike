"""Виды мобов: описание в TOML и создание экземпляров."""

import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from roguelike.domain.behaviors import (
    AggressiveBehavior,
    CowardBehavior,
    MobBehavior,
    PassiveBehavior,
)
from roguelike.domain.entities import Mob
from roguelike.domain.geometry import Position

BEHAVIORS: Mapping[str, Callable[[], MobBehavior]] = {
    "aggressive": AggressiveBehavior,
    "passive": PassiveBehavior,
    "coward": CowardBehavior,
}
"""Имена стратегий в файлах контента и соответствующие им классы."""


class ContentError(ValueError):
    """Ошибка в файлах контента."""


@dataclass(frozen=True, slots=True)
class MobKind:
    """Вид моба: общие для всех экземпляров характеристики."""

    id: str
    name: str
    symbol: str
    max_hp: int
    attack: int
    defense: int
    speed: int
    behavior: str
    xp_reward: int
    sight_radius: int
    min_depth: int
    weight: int

    def spawn(self, pos: Position) -> Mob:
        """Создаёт моба этого вида с собственным объектом поведения."""
        return Mob(
            name=self.name,
            pos=pos,
            max_hp=self.max_hp,
            attack=self.attack,
            defense=self.defense,
            speed=self.speed,
            kind_id=self.id,
            symbol=self.symbol,
            behavior=BEHAVIORS[self.behavior](),
            xp_reward=self.xp_reward,
            sight_radius=self.sight_radius,
        )


def load_mob_kinds(path: Path) -> dict[str, MobKind]:
    """Читает виды мобов из TOML-файла.

    Raises:
        ContentError: Файл некорректен.
    """
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        raise ContentError(f"{path}: {error}") from error
    return parse_mob_kinds(data, source=str(path))


def parse_mob_kinds(data: Mapping[str, Any], source: str = "<data>") -> dict[str, MobKind]:
    """Проверяет и разбирает таблицу видов мобов ``{id: {поле: значение}}``.

    Raises:
        ContentError: Не хватает полей, неверный тип или значение.
    """
    kinds = {}
    for kind_id, table in data.items():
        where = f"{source}: [{kind_id}]"
        if not isinstance(table, Mapping):
            raise ContentError(f"{where}: ожидается таблица")
        name = _str(table, "name", where)
        symbol = _str(table, "symbol", where)
        if len(symbol) != 1:
            raise ContentError(f"{where}: symbol должен быть одним символом")
        behavior = _str(table, "behavior", where)
        if behavior not in BEHAVIORS:
            known = ", ".join(sorted(BEHAVIORS))
            raise ContentError(f"{where}: неизвестное поведение {behavior!r} (есть: {known})")
        kinds[kind_id] = MobKind(
            id=kind_id,
            name=name,
            symbol=symbol,
            max_hp=_int(table, "hp", where, minimum=1),
            attack=_int(table, "attack", where, minimum=0),
            defense=_int(table, "defense", where, minimum=0),
            speed=_int(table, "speed", where, minimum=1),
            behavior=behavior,
            xp_reward=_int(table, "xp", where, minimum=0),
            sight_radius=_int(table, "sight", where, minimum=1),
            min_depth=_int(table, "min_depth", where, minimum=1),
            weight=_int(table, "weight", where, minimum=1),
        )
    return kinds


def _str(table: Mapping[str, Any], key: str, where: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value:
        raise ContentError(f"{where}: поле {key!r} должно быть непустой строкой")
    return value


def _int(table: Mapping[str, Any], key: str, where: str, minimum: int) -> int:
    value = table.get(key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ContentError(f"{where}: поле {key!r} должно быть целым числом")
    if value < minimum:
        raise ContentError(f"{where}: поле {key!r} должно быть не меньше {minimum}")
    return value
