"""Очерёдность ходов на основе энергии."""

from random import Random

from roguelike.domain.state import GameState, RunStatus

ACTION_COST = 100
"""Энергия, которую тратит одно действие."""


class TurnScheduler:
    """Продвигает мир после действия игрока.

    Каждый актор накапливает энергию со своей скоростью и действует, когда энергии
    хватает на действие. Моб со скоростью 200 ходит дважды за ход игрока, со
    скоростью 50 — раз в два хода.
    """

    def advance(self, state: GameState, rng: Random) -> None:
        """Списывает энергию за ход игрока и даёт мобам действовать.

        Мир продвигается, пока игрок снова не накопит энергию на действие
        или забег не закончится.
        """
        player = state.player
        player.energy -= ACTION_COST
        while player.energy < ACTION_COST and state.status is RunStatus.IN_PROGRESS:
            player.energy += player.speed
            for mob in list(state.level.mobs):
                if mob.is_dead:
                    continue
                mob.energy += mob.speed
                while (
                    mob.energy >= ACTION_COST
                    and not mob.is_dead
                    and state.status is RunStatus.IN_PROGRESS
                ):
                    action = mob.behavior.next_action(mob, state, rng)
                    state.perform(mob, action, rng)
                    mob.behavior = mob.behavior.advance()
                    mob.energy -= ACTION_COST
                    if not mob.is_dead:
                        was_panicking = mob.is_panicking
                        mob.end_turn()
                        if was_panicking and not mob.is_panicking:
                            state.log.append(f"{mob.name} приходит в себя.")
