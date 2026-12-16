"""GameView — всё, что нужно интерфейсу для отрисовки, без игровой логики."""

from dataclasses import dataclass
from enum import Enum, auto

from roguelike.domain.geometry import Position
from roguelike.domain.state import GameState

RUNE_SYMBOL = "&"
SEAL_SYMBOL = "*"
PLAYER_SYMBOL = "@"
MESSAGE_LINES = 4


class CellKind(Enum):
    """Как отображать клетку."""

    HIDDEN = auto()
    REMEMBERED = auto()
    VISIBLE = auto()
    PLAYER = auto()
    MOB = auto()
    CONFUSED_MOB = auto()
    OBJECT = auto()


@dataclass(frozen=True, slots=True)
class ViewCell:
    """Символ клетки и способ его отображения."""

    char: str
    kind: CellKind


@dataclass(frozen=True, slots=True)
class GameView:
    """Снимок состояния для отрисовки.

    Attributes:
        cells: Клетки карты по строкам.
        status: Строка характеристик.
        messages: Последние сообщения журнала.
    """

    cells: list[list[ViewCell]]
    status: str
    messages: list[str]


def build_view(state: GameState, total_depth: int) -> GameView:
    """Строит ``GameView``: видимые клетки, запомненные клетки и существа в поле зрения."""
    level, player = state.level, state.player
    hidden = ViewCell(" ", CellKind.HIDDEN)
    cells: list[list[ViewCell]] = []
    for y in range(level.map.height):
        row = []
        for x in range(level.map.width):
            pos = Position(x, y)
            if pos in state.visible:
                row.append(ViewCell(_static_char(state, pos), _static_kind(state, pos, True)))
            elif pos in level.explored:
                row.append(ViewCell(_static_char(state, pos), _static_kind(state, pos, False)))
            else:
                row.append(hidden)
        cells.append(row)
    for mob in level.mobs:
        if mob.pos in state.visible:
            kind = CellKind.CONFUSED_MOB if mob.is_confused else CellKind.MOB
            cells[mob.pos.y][mob.pos.x] = ViewCell(mob.symbol, kind)
    cells[player.pos.y][player.pos.x] = ViewCell(PLAYER_SYMBOL, CellKind.PLAYER)

    rune = "есть" if level.key_picked else "нет"
    status = (
        f"Ярус {level.depth}/{total_depth}  HP {player.hp}/{player.max_hp}  "
        f"Ур {player.level} ({player.xp}/{player.xp_to_next_level})  "
        f"Атк {player.attack}  Защ {player.defense}  Руна: {rune}"
    )
    return GameView(cells, status, state.log[-MESSAGE_LINES:])


def _static_char(state: GameState, pos: Position) -> str:
    level = state.level
    if level.rune == pos:
        return RUNE_SYMBOL
    if level.seal == pos:
        return SEAL_SYMBOL
    return level.map.tile_at(pos).value


def _static_kind(state: GameState, pos: Position, visible: bool) -> CellKind:
    if pos in (state.level.rune, state.level.seal):
        return CellKind.OBJECT
    return CellKind.VISIBLE if visible else CellKind.REMEMBERED
