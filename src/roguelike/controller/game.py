"""Игровой цикл."""

from random import Random

from roguelike.controller.commands import QuitCommand
from roguelike.controller.scheduler import TurnScheduler
from roguelike.domain.entities import Player
from roguelike.domain.geometry import Position
from roguelike.domain.state import GameState, RunStatus
from roguelike.generation.rooms import RoomsLevelGenerator
from roguelike.ui.base import UserInterface
from roguelike.ui.view import build_view

TOTAL_DEPTH = 6
"""Число ярусов; на последнем лежит Каменная Печать."""


def new_player() -> Player:
    """Персонаж в начале забега."""
    return Player(name="Шахтёр", pos=Position(0, 0), max_hp=30, attack=4, defense=1)


class GameController:
    """Игровой цикл: читает команды, продвигает мир, переводит на следующие ярусы."""

    def __init__(
        self,
        ui: UserInterface,
        generator: RoomsLevelGenerator,
        rng: Random,
        total_depth: int = TOTAL_DEPTH,
    ) -> None:
        """Создаёт контроллер."""
        self.ui = ui
        self.generator = generator
        self.rng = rng
        self.total_depth = total_depth
        self.scheduler = TurnScheduler()

    def new_game(self) -> GameState:
        """Создаёт забег на первом ярусе."""
        level = self.generator.generate(1, self.rng, final=self.total_depth == 1)
        state = GameState(player=new_player(), level=level)
        state.enter_level(level)
        state.log.append(
            "Вы спускаетесь в рудник. Найдите руну яруса (&), чтобы открыть дверь (>)."
        )
        return state

    def run(self) -> GameState:
        """Играет один забег до победы, смерти или выхода и возвращает итоговое состояние."""
        state = self.new_game()
        while state.status is RunStatus.IN_PROGRESS:
            self.ui.render(build_view(state, self.total_depth))
            command = self.ui.read_command()
            if isinstance(command, QuitCommand):
                break
            self.step(state, command.execute(state, self.rng).spent_turn)
        self.ui.show_screen(self.summary(state))
        return state

    def step(self, state: GameState, spent_turn: bool) -> None:
        """Продвигает мир после команды и переводит на следующий ярус, если пора."""
        if spent_turn and state.status is RunStatus.IN_PROGRESS:
            self.scheduler.advance(state, self.rng)
        if state.status is RunStatus.IN_PROGRESS and state.on_open_exit:
            depth = state.level.depth + 1
            level = self.generator.generate(depth, self.rng, final=depth == self.total_depth)
            state.enter_level(level)
            if level.seal is not None:
                state.log.append(f"Ярус {depth}. Где-то здесь Каменная Печать (*).")
            else:
                state.log.append(f"Вы спускаетесь на ярус {depth}.")
            return
        state.update_fov()

    def summary(self, state: GameState) -> list[str]:
        """Строки экрана итогов."""
        headline = {
            RunStatus.WON: "Каменная Печать возвращена. Победа!",
            RunStatus.DEAD: "Вы погибли.",
            RunStatus.IN_PROGRESS: "Забег прерван.",
        }[state.status]
        player = state.player
        return [
            headline,
            "",
            f"Ярус: {state.level.depth} из {self.total_depth}",
            f"Уровень персонажа: {player.level}",
            f"Убито мобов: {state.kills}",
        ]
