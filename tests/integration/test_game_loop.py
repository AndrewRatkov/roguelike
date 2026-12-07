"""Игровой цикл целиком через FakeUserInterface."""

from pathlib import Path
from random import Random

from roguelike.controller.commands import Command, MoveCommand, PickUpCommand, QuitCommand
from roguelike.controller.game import GameController
from roguelike.domain.geometry import Direction
from roguelike.domain.state import RunStatus
from roguelike.generation.campaign import Campaign
from roguelike.ui.fake import FakeUserInterface
from tests.data import LEVELS_DIR, fantasy, scifi

CORRIDOR = 'map = """\n#######\n#@&..>#\n#######\n"""\n'
FINAL = 'map = """\n#######\n#@...*#\n#######\n"""\n'


def corridor_campaign(tmp_path: Path, depths: int) -> Campaign:
    for depth in range(1, depths + 1):
        text = FINAL if depth == depths else CORRIDOR
        (tmp_path / f"{depth}.toml").write_text(text, encoding="utf-8")
    return Campaign(depths, {d: tmp_path / f"{d}.toml" for d in range(1, depths + 1)})


def through_level(final: bool) -> list[Command | QuitCommand]:
    right = MoveCommand(Direction.RIGHT)
    if final:
        return [right, right, right, right, PickUpCommand()]
    return [right, PickUpCommand(), right, right, right]


def test_full_run_to_victory_on_file_levels(tmp_path: Path) -> None:
    commands = [cmd for depth in range(1, 4) for cmd in through_level(depth == 3)]
    ui = FakeUserInterface(commands)
    controller = GameController(ui, fantasy(), corridor_campaign(tmp_path, 3), Random(0))
    state = controller.run()
    assert state.status is RunStatus.WON
    assert state.level.depth == 3
    assert "Победа" in ui.screens[-1][0]
    assert {view.status.split()[1] for view in ui.rendered} == {"1/3", "2/3", "3/3"}


def test_quit_ends_run_with_summary() -> None:
    ui = FakeUserInterface([QuitCommand()])
    campaign = Campaign.load(LEVELS_DIR / "campaign.toml")
    state = GameController(ui, scifi(), campaign, Random(1)).run()
    assert state.status is RunStatus.IN_PROGRESS
    assert state.level.name == "Верхние штольни"
    assert any("Научная фантастика" in message for message in state.log)
    assert ui.screens[-1][0] == "Забег прерван."


def test_mixed_campaign_builds_generated_levels() -> None:
    campaign = Campaign(3, {})
    controller = GameController(FakeUserInterface([]), fantasy(), campaign, Random(2))
    assert controller.build_level(1).name == ""
    assert controller.build_level(3).seal is not None


def test_random_play_on_real_levels_never_crashes() -> None:
    rng = Random(3)
    commands: list[Command | QuitCommand] = [
        MoveCommand(rng.choice(list(Direction))) if rng.random() < 0.9 else PickUpCommand()
        for _ in range(400)
    ]
    ui = FakeUserInterface(commands)
    campaign = Campaign(6, {})
    state = GameController(ui, fantasy(), campaign, Random(5)).run()
    assert ui.screens
    assert state.status in (RunStatus.IN_PROGRESS, RunStatus.DEAD)
