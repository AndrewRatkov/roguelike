"""Игровой цикл."""

from random import Random

from roguelike.content.factories import MobFactory
from roguelike.controller.commands import QuitCommand
from roguelike.controller.scheduler import TurnScheduler
from roguelike.domain.entities import Player
from roguelike.domain.geometry import Position
from roguelike.domain.state import GameState, Level, RunStatus
from roguelike.generation.builder import LevelBuilder
from roguelike.generation.campaign import Campaign
from roguelike.ui.base import UserInterface
from roguelike.ui.view import build_view


def new_player() -> Player:
    """Персонаж в начале забега."""
    return Player(name="Шахтёр", pos=Position(0, 0), max_hp=30, attack=4, defense=1)


class GameController:
    """Игровой цикл: читает команды, продвигает мир, переводит на следующие ярусы."""

    def __init__(
        self,
        ui: UserInterface,
        factory: MobFactory,
        campaign: Campaign,
        rng: Random,
    ) -> None:
        """Создаёт контроллер.

        Args:
            ui: Интерфейс пользователя.
            factory: Фабрика мобов выбранного стиля.
            campaign: Число ярусов и файлы уровней.
            rng: Общий источник случайности.
        """
        self.ui = ui
        self.factory = factory
        self.campaign = campaign
        self.rng = rng
        self.scheduler = TurnScheduler()

    @property
    def total_depth(self) -> int:
        """Число ярусов в забеге."""
        return self.campaign.depths

    def build_level(self, depth: int) -> Level:
        """Собирает уровень яруса ``depth`` строителем: из файла кампании или процедурно."""
        builder = (
            LevelBuilder(self.rng)
            .depth(depth)
            .final(depth == self.total_depth)
            .mob_factory(self.factory)
        )
        path = self.campaign.file_for(depth)
        return (builder.from_file(path) if path else builder.generated()).build()

    def new_game(self) -> GameState:
        """Создаёт забег на первом ярусе."""
        level = self.build_level(1)
        state = GameState(player=new_player(), level=level)
        state.enter_level(level)
        state.log.append(f"Стиль: {self.factory.title}.")
        state.log.append("Найдите руну яруса (&), чтобы открыть дверь (>).")
        if level.name:
            state.log.append(f"Ярус 1: {level.name}.")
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
            level = self.build_level(depth)
            state.enter_level(level)
            title = f"Ярус {depth}" + (f": {level.name}" if level.name else "")
            if level.seal is not None:
                state.log.append(f"{title}. Где-то здесь Каменная Печать (*).")
            else:
                state.log.append(f"Вы спускаетесь. {title}.")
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
