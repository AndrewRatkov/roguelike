"""Раскладка уровня — промежуточный результат до расстановки мобов."""

from dataclasses import dataclass, field

from roguelike.content.mobs import Role
from roguelike.domain.game_map import GameMap
from roguelike.domain.geometry import Position


@dataclass
class LevelLayout:
    """Карта и места для объектов; мобов расставляет ``LevelBuilder`` через фабрику.

    Attributes:
        map: Карта.
        start: Стартовая клетка игрока.
        rune: Клетка руны или ``None`` (на последнем ярусе руны нет).
        seal: Клетка Каменной Печати (только на последнем ярусе).
        mob_spots: Клетки мобов и их роли; ``None`` — роль выбирает строитель.
        name: Название уровня (для уровней из файла).
    """

    map: GameMap
    start: Position
    rune: Position | None = None
    seal: Position | None = None
    mob_spots: list[tuple[Position, Role | None]] = field(default_factory=list)
    name: str = ""
