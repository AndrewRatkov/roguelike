"""Виды мобов: роли, описание в TOML и создание прототипов."""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from roguelike.domain.behaviors import (
    AggressiveBehavior,
    CowardBehavior,
    MobBehavior,
    PassiveBehavior,
    ReplicatingBehavior,
)
from roguelike.domain.entities import Mob
from roguelike.domain.geometry import Position


class Role(Enum):
    """Роль моба в семействе (стиле): определяет его поведение.

    Значение — имя роли в файлах контента и в легенде файлов уровней.
    """

    AGGRESSIVE = "aggressive"
    PASSIVE = "passive"
    COWARD = "coward"
    REPLICATING = "replicating"


DEFAULT_PANIC_THRESHOLD = 0.3
"""Доля здоровья, ниже которой моб паникует, если в файле не указано ``panic``."""

DEFAULT_REGEN_INTERVAL = 5
"""Раз в сколько ходов моб восстанавливает 1 HP, если в файле не указано ``regen``."""


class ContentError(ValueError):
    """Ошибка в файлах контента."""


@dataclass(frozen=True, slots=True)
class MobKind:
    """Вид моба: общие для всех экземпляров характеристики."""

    id: str
    name: str
    symbol: str
    role: Role
    max_hp: int
    attack: int
    defense: int
    speed: int
    xp_reward: int
    sight_radius: int
    min_depth: int
    weight: int
    replicate_chance: float = 0.0
    panic_threshold: float = DEFAULT_PANIC_THRESHOLD
    regen_interval: int = DEFAULT_REGEN_INTERVAL

    def make_behavior(self) -> MobBehavior:
        """Стратегия поведения, соответствующая роли."""
        match self.role:
            case Role.AGGRESSIVE:
                return AggressiveBehavior()
            case Role.PASSIVE:
                return PassiveBehavior()
            case Role.COWARD:
                return CowardBehavior()
            case Role.REPLICATING:
                return ReplicatingBehavior(self.replicate_chance)

    def make_prototype(self) -> Mob:
        """Эталонный моб этого вида; новые мобы получаются его клонированием."""
        return Mob(
            name=self.name,
            pos=Position(0, 0),
            max_hp=self.max_hp,
            attack=self.attack,
            defense=self.defense,
            speed=self.speed,
            kind_id=self.id,
            symbol=self.symbol,
            behavior=self.make_behavior(),
            xp_reward=self.xp_reward,
            sight_radius=self.sight_radius,
            panic_threshold=self.panic_threshold,
            regen_interval=self.regen_interval,
        )


@dataclass(frozen=True, slots=True)
class StyleContent:
    """Содержимое файла стиля: название и виды мобов."""

    title: str
    kinds: dict[str, MobKind]


def load_style(path: Path) -> StyleContent:
    """Читает файл стиля мобов.

    Raises:
        ContentError: Файла нет или он некорректен.
    """
    if not path.is_file():
        raise ContentError(f"не найден файл {path}")
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        raise ContentError(f"{path}: {error}") from error
    return parse_style(data, source=str(path))


def parse_style(data: Mapping[str, Any], source: str = "<data>") -> StyleContent:
    """Проверяет и разбирает файл стиля: ``title`` и таблицу ``[mobs.<id>]``.

    Стиль обязан содержать агрессивного моба, доступного с первого яруса: он
    используется, когда на глубине нет мобов нужной роли.

    Raises:
        ContentError: Не хватает полей, неверный тип или значение.
    """
    title = _str(data, "title", source)
    mobs = data.get("mobs")
    if not isinstance(mobs, Mapping) or not mobs:
        raise ContentError(f"{source}: нужна непустая таблица [mobs]")
    kinds = parse_mob_kinds(mobs, source)
    if not any(k.role is Role.AGGRESSIVE and k.min_depth == 1 for k in kinds.values()):
        raise ContentError(f"{source}: нужен агрессивный моб с min_depth = 1")
    return StyleContent(title, kinds)


def parse_mob_kinds(data: Mapping[str, Any], source: str = "<data>") -> dict[str, MobKind]:
    """Проверяет и разбирает таблицу видов мобов ``{id: {поле: значение}}``.

    Raises:
        ContentError: Не хватает полей, неверный тип или значение.
    """
    kinds = {}
    for kind_id, table in data.items():
        where = f"{source}: [mobs.{kind_id}]"
        if not isinstance(table, Mapping):
            raise ContentError(f"{where}: ожидается таблица")
        symbol = _str(table, "symbol", where)
        if len(symbol) != 1:
            raise ContentError(f"{where}: symbol должен быть одним символом")
        role_name = _str(table, "role", where)
        try:
            role = Role(role_name)
        except ValueError:
            known = ", ".join(role.value for role in Role)
            raise ContentError(f"{where}: неизвестная роль {role_name!r} (есть: {known})") from None
        chance = 0.0
        if role is Role.REPLICATING:
            chance = _probability(table, "replicate_chance", where)
        kinds[kind_id] = MobKind(
            id=kind_id,
            name=_str(table, "name", where),
            symbol=symbol,
            role=role,
            max_hp=_int(table, "hp", where, minimum=1),
            attack=_int(table, "attack", where, minimum=0),
            defense=_int(table, "defense", where, minimum=0),
            speed=_int(table, "speed", where, minimum=1),
            xp_reward=_int(table, "xp", where, minimum=0),
            sight_radius=_int(table, "sight", where, minimum=1),
            min_depth=_int(table, "min_depth", where, minimum=1),
            weight=_int(table, "weight", where, minimum=1),
            replicate_chance=chance,
            panic_threshold=_optional_probability(
                table, "panic", where, DEFAULT_PANIC_THRESHOLD, upper_exclusive=True
            ),
            regen_interval=_optional_int(table, "regen", where, DEFAULT_REGEN_INTERVAL),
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


def _optional_int(table: Mapping[str, Any], key: str, where: str, default: int) -> int:
    return _int(table, key, where, minimum=0) if key in table else default


def _optional_probability(
    table: Mapping[str, Any], key: str, where: str, default: float, upper_exclusive: bool
) -> float:
    if key not in table:
        return default
    value = _probability(table, key, where)
    if upper_exclusive and value >= 1:
        raise ContentError(f"{where}: поле {key!r} должно быть меньше 1")
    return value


def _probability(table: Mapping[str, Any], key: str, where: str) -> float:
    value = table.get(key)
    if not isinstance(value, int | float) or isinstance(value, bool) or not 0 <= value <= 1:
        raise ContentError(f"{where}: поле {key!r} должно быть числом от 0 до 1")
    return float(value)
