from random import Random

from roguelike.controller.commands import QUIT, MoveCommand, PickUpCommand
from roguelike.controller.presenter import build_view
from roguelike.domain.fov import visible_cells
from roguelike.domain.game_map import GameMap
from roguelike.domain.geometry import Direction, Position
from roguelike.domain.state import RunStatus
from roguelike.ui.view import CellKind
from tests.factories import make_mob, make_player, make_state

ROWS = [
    "#######",
    "#...#.#",
    "#....>#",
    "#######",
]


def test_fov_stops_at_walls() -> None:
    game_map = GameMap.from_rows(ROWS)
    seen = visible_cells(game_map, Position(1, 1), radius=8)
    assert Position(4, 1) in seen  # стена видна
    assert Position(5, 1) not in seen  # за стеной — нет
    assert Position(5, 2) in seen


def test_exit_locked_until_rune_picked() -> None:
    state = make_state(make_player(Position(4, 2)), rows=ROWS)
    state.level.rune = Position(3, 2)
    assert not MoveCommand(Direction.RIGHT).execute(state, Random(0)).spent_turn
    assert state.player.pos == Position(4, 2)
    assert "заперта" in state.log[-1]

    state.player.pos = Position(3, 2)
    assert PickUpCommand().execute(state, Random(0)).spent_turn
    assert state.level.key_picked and state.level.rune is None

    state.player.pos = Position(4, 2)
    MoveCommand(Direction.RIGHT).execute(state, Random(0))
    assert state.on_open_exit


def test_pick_up_nothing_spends_no_turn() -> None:
    state = make_state(make_player(Position(1, 1)), rows=ROWS)
    assert not PickUpCommand().execute(state, Random(0)).spent_turn


def test_seal_wins() -> None:
    state = make_state(make_player(Position(1, 1)), rows=ROWS)
    state.level.seal = Position(1, 1)
    PickUpCommand().execute(state, Random(0))
    assert state.status is RunStatus.WON


def test_view_shows_only_visible_mobs_and_remembers_map() -> None:
    hidden_mob = make_mob(Position(5, 1))
    state = make_state(make_player(Position(1, 1)), [hidden_mob], rows=ROWS)
    state.update_fov()
    view = build_view(state, total_depth=6)
    assert view.cells[1][1].kind is CellKind.PLAYER
    assert view.cells[1][5].kind is CellKind.HIDDEN
    assert "Ярус 1/6" in view.status

    state.player.pos = Position(5, 2)
    state.update_fov()
    state.player.pos = Position(1, 2)
    state.visible = {Position(1, 2)}
    view = build_view(state, total_depth=6)
    assert view.cells[2][5].kind is CellKind.REMEMBERED
    assert view.cells[1][5].kind is CellKind.REMEMBERED  # моб не виден, клетка помнится


def test_confused_mob_marked_in_view() -> None:
    mob = make_mob(Position(2, 1))
    mob.confuse(3)
    state = make_state(make_player(Position(1, 1)), [mob], rows=ROWS)
    state.update_fov()
    assert build_view(state, 6).cells[1][2].kind is CellKind.CONFUSED_MOB


def test_panicking_mob_marked_in_view() -> None:
    mob = make_mob(Position(2, 1), max_hp=10)
    mob.take_damage(8)
    state = make_state(make_player(Position(1, 1)), [mob], rows=ROWS)
    state.update_fov()
    assert build_view(state, 6).cells[1][2].kind is CellKind.PANICKED_MOB


def test_quit_command_abandons_run() -> None:
    state = make_state(make_player(Position(1, 1)), rows=ROWS)
    assert not QUIT.execute(state, Random(0)).spent_turn
    assert state.status is RunStatus.ABANDONED
