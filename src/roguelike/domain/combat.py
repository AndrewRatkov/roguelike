"""Боевая система.

Бой происходит, когда существо пытается занять клетку другого. Атакующий бьёт
первым; если защищающийся выжил, он отвечает ударом. Урон равен
``max(1, атака - защита)``. Существо со здоровьем 0 и меньше погибает.
"""

from dataclasses import dataclass, field
from random import Random

from roguelike.domain.entities import Entity, Mob, Player

MIN_DAMAGE = 1


@dataclass
class CombatReport:
    """Итог стычки.

    Attributes:
        messages: Сообщения для журнала.
        killed: Погибшие в стычке.
    """

    messages: list[str] = field(default_factory=list)
    killed: list[Entity] = field(default_factory=list)


def damage_dealt(attacker: Entity, defender: Entity) -> int:
    """Урон одного удара: атака минус защита, но не меньше ``MIN_DAMAGE``."""
    return max(MIN_DAMAGE, attacker.attack - defender.defense)


def exchange_blows(attacker: Entity, defender: Entity, rng: Random) -> CombatReport:
    """Стычка: атакующий бьёт, выживший защищающийся отвечает."""
    report = CombatReport()
    _strike(attacker, defender, rng, report)
    if not defender.is_dead:
        _strike(defender, attacker, rng, report)
    return report


def _strike(striker: Entity, target: Entity, rng: Random, report: CombatReport) -> None:
    damage = damage_dealt(striker, target)
    was_panicking = isinstance(target, Mob) and target.is_panicking
    target.take_damage(damage)
    report.messages.append(f"{striker.name} бьёт: {target.name} −{damage} HP")
    if target.is_dead:
        report.killed.append(target)
        report.messages.append(f"{target.name} погибает")
        return
    if isinstance(target, Mob) and target.is_panicking and not was_panicking:
        report.messages.append(f"{target.name} в панике!")
    if (
        isinstance(striker, Player)
        and isinstance(target, Mob)
        and rng.random() < striker.confuse_chance
    ):
        target.confuse(striker.confuse_turns)
        report.messages.append(f"{target.name} оглушён на {striker.confuse_turns} хода")
