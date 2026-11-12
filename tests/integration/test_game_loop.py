"""Игровой цикл целиком через FakeUserInterface."""

from pathlib import Path
from random import Random

from roguelike.content.registry import ContentRegistry
from roguelike.controller.commands import Command, MoveCommand, PickUpCommand, QuitCommand
from roguelike.controller.game import GameController
from roguelike.domain.game_map import GameMap
from roguelike.domain.geometry import Direction, Position
from roguelike.domain.state import Level, RunStatus
from roguelike.generation.rooms import RoomsLevelGenerator
from roguelike.ui.fake import FakeUserInterface

REGISTRY = ContentRegistry.load(Path(__file__).resolve().parents[2] / "data" / "content")


class CorridorGenerator(RoomsLevelGenerator):
    """Предсказуемые уровни: коридор, руна рядом со стартом, выход в конце, мобов нет."""

    def __init__(self) -> None:
        super().__init__(REGISTRY)

    def generate(self, depth: int, rng: Random, final: bool = False) -> Level:
        row = "#....*#" if final else "#....>#"
        game_map = GameMap.from_rows(["#######", row.replace("*", "."), "#######"])
        if final:
            return Level(game_map, depth=depth, start=Position(1, 1), seal=Position(5, 1))
        return Level(game_map, depth=depth, start=Position(1, 1), rune=Position(2, 1))


def through_level(final: bool) -> list[Command | QuitCommand]:
    right = MoveCommand(Direction.RIGHT)
    if final:
        return [right, right, right, right, PickUpCommand()]
    return [right, PickUpCommand(), right, right, right]


def test_full_run_to_victory() -> None:
    commands = [cmd for depth in range(1, 4) for cmd in through_level(depth == 3)]
    ui = FakeUserInterface(commands)
    state = GameController(ui, CorridorGenerator(), Random(0), total_depth=3).run()
    assert state.status is RunStatus.WON
    assert state.level.depth == 3
    assert "Победа" in ui.screens[-1][0]
    assert {view.status.split()[1] for view in ui.rendered} == {"1/3", "2/3", "3/3"}


def test_quit_ends_run_with_summary() -> None:
    ui = FakeUserInterface([QuitCommand()])
    state = GameController(ui, RoomsLevelGenerator(REGISTRY), Random(1)).run()
    assert state.status is RunStatus.IN_PROGRESS
    assert len(ui.rendered) == 1
    assert ui.screens[-1][0] == "Забег прерван."


def test_random_play_on_real_levels_never_crashes() -> None:
    rng = Random(3)
    directions = list(Direction)
    commands: list[Command | QuitCommand] = [
        MoveCommand(rng.choice(directions)) if rng.random() < 0.9 else PickUpCommand()
        for _ in range(400)
    ]
    ui = FakeUserInterface(commands)
    state = GameController(ui, RoomsLevelGenerator(REGISTRY), Random(5)).run()
    assert ui.screens  # экран итогов показан при любом исходе
    assert state.status in (RunStatus.IN_PROGRESS, RunStatus.DEAD)
