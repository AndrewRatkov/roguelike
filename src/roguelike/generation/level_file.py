"""Загрузка уровня из файла.

Уровень — TOML-файл с названием и картой в виде многострочной строки::

    name = "Верхние штольни"
    map = \"\"\"
    ########
    #@..a.&#
    #......>
    ########
    \"\"\"

Символы карты: ``#`` — стена, ``.`` — пол, ``@`` — старт, ``>`` — выход,
``&`` — руна, ``*`` — Каменная Печать. Мобы задаются ролью, а не видом:
``a`` — агрессивный, ``p`` — пассивный, ``c`` — трусливый, ``m`` — размножающийся.
Конкретный вид выбирает фабрика мобов, поэтому уровень подходит для любого стиля.
"""

import tomllib
from collections import deque
from pathlib import Path

from roguelike.content.mobs import Role
from roguelike.domain.game_map import GameMap, Tile
from roguelike.domain.geometry import Position
from roguelike.generation.layout import LevelLayout

MOB_SYMBOLS = {
    "a": Role.AGGRESSIVE,
    "p": Role.PASSIVE,
    "c": Role.COWARD,
    "m": Role.REPLICATING,
}
OBJECT_SYMBOLS = {"@", "&", "*"}


class LevelFileError(ValueError):
    """Некорректный файл уровня."""


def load_level_file(path: Path, final: bool) -> LevelLayout:
    """Читает и проверяет файл уровня.

    Args:
        path: Путь к TOML-файлу.
        final: Уровень последний: на нём должна быть Печать, а не выход и руна.

    Raises:
        LevelFileError: Файла нет, формат неверен или уровень непроходим.
    """
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except FileNotFoundError:
        raise LevelFileError(f"не найден файл уровня {path}") from None
    except tomllib.TOMLDecodeError as error:
        raise LevelFileError(f"{path}: {error}") from error
    raw_map = data.get("map")
    if not isinstance(raw_map, str):
        raise LevelFileError(f"{path}: нужно строковое поле 'map'")
    name = data.get("name", "")
    if not isinstance(name, str):
        raise LevelFileError(f"{path}: поле 'name' должно быть строкой")
    try:
        layout = parse_level_map(raw_map.strip("\n").splitlines(), final)
    except LevelFileError as error:
        raise LevelFileError(f"{path}: {error}") from None
    layout.name = name
    return layout


def parse_level_map(rows: list[str], final: bool) -> LevelLayout:
    """Разбирает текстовую карту уровня и проверяет её.

    Raises:
        LevelFileError: Карта некорректна.
    """
    if not rows or any(len(row) != len(rows[0]) for row in rows):
        raise LevelFileError("карта должна быть непустым прямоугольником")
    tiles: list[list[Tile]] = []
    found: dict[str, list[Position]] = {symbol: [] for symbol in OBJECT_SYMBOLS | {">"}}
    spots: list[tuple[Position, Role | None]] = []
    for y, row in enumerate(rows):
        tile_row = []
        for x, char in enumerate(row):
            pos = Position(x, y)
            if char in ("#", ".", ">"):
                tile_row.append(Tile(char))
                if char == ">":
                    found[">"].append(pos)
                continue
            if char in OBJECT_SYMBOLS:
                found[char].append(pos)
            elif char in MOB_SYMBOLS:
                spots.append((pos, MOB_SYMBOLS[char]))
            else:
                raise LevelFileError(f"неизвестный символ {char!r} в клетке ({x}, {y})")
            tile_row.append(Tile.FLOOR)
        tiles.append(tile_row)

    starts, exits, runes, seals = found["@"], found[">"], found["&"], found["*"]
    if len(starts) != 1:
        raise LevelFileError("на карте должен быть ровно один старт '@'")
    if final and (exits or runes or len(seals) != 1):
        raise LevelFileError("на последнем ярусе нужна одна Печать '*' и нет выхода и руны")
    if not final and (seals or len(exits) != 1 or len(runes) != 1):
        raise LevelFileError("на ярусе нужны ровно один выход '>' и одна руна '&', без Печати")

    game_map = GameMap(tiles)
    reachable = _reachable(game_map, starts[0])
    targets = [*exits, *runes, *seals]
    if not all(target in reachable for target in targets):
        raise LevelFileError("выход, руна или Печать недостижимы от старта")
    return LevelLayout(
        game_map,
        starts[0],
        rune=runes[0] if runes else None,
        seal=seals[0] if seals else None,
        mob_spots=spots,
    )


def _reachable(game_map: GameMap, start: Position) -> set[Position]:
    seen, queue = {start}, deque([start])
    while queue:
        for nxt in queue.popleft().neighbors():
            if nxt not in seen and game_map.is_walkable(nxt):
                seen.add(nxt)
                queue.append(nxt)
    return seen
