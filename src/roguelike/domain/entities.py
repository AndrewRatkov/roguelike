"""Существа на карте: игрок и мобы."""

from dataclasses import dataclass, field

from roguelike.domain.behaviors import ConfusedBehavior, MobBehavior
from roguelike.domain.geometry import Position
from roguelike.domain.mob_states import CalmState, MobState, PanicState

NORMAL_SPEED = 100
"""Скорость обычного существа: одно действие за ход игрока."""

XP_PER_LEVEL = 10
"""Опыт до следующего уровня равен ``XP_PER_LEVEL * текущий уровень``."""

HP_PER_LEVEL = 5
ATTACK_PER_LEVEL = 1
DEFENSE_PER_LEVEL = 1


@dataclass(eq=False, kw_only=True)
class Entity:
    """Общие свойства игрока и мобов.

    Attributes:
        name: Имя для сообщений.
        pos: Позиция на карте.
        max_hp: Максимальное здоровье.
        attack: Сила атаки.
        defense: Защита; вычитается из урона атакующего.
        speed: Скорость накопления энергии (обычная — 100), см. ``TurnScheduler``.
        hp: Текущее здоровье; при создании равно ``max_hp``.
        energy: Накопленная энергия хода.
    """

    name: str
    pos: Position
    max_hp: int
    attack: int
    defense: int
    speed: int = NORMAL_SPEED
    hp: int = field(init=False)
    energy: int = 0

    def __post_init__(self) -> None:
        if self.max_hp <= 0:
            raise ValueError("max_hp должно быть положительным")
        if self.attack < 0 or self.defense < 0:
            raise ValueError("атака и защита не могут быть отрицательными")
        if self.speed <= 0:
            raise ValueError("скорость должна быть положительной")
        self.hp = self.max_hp

    @property
    def is_dead(self) -> bool:
        """Существо погибло: здоровье 0 или меньше."""
        return self.hp <= 0

    def take_damage(self, amount: int) -> None:
        """Уменьшает здоровье на ``amount``."""
        if amount < 0:
            raise ValueError("урон не может быть отрицательным")
        self.hp -= amount


@dataclass(eq=False, kw_only=True)
class Player(Entity):
    """Персонаж игрока.

    Attributes:
        level: Уровень персонажа.
        xp: Опыт, накопленный на текущем уровне.
        confuse_chance: Вероятность оглушить моба своим ударом (0..1).
        confuse_turns: Сколько ходов моба длится оглушение.
    """

    level: int = 1
    xp: int = 0
    confuse_chance: float = 0.25
    confuse_turns: int = 3

    @property
    def xp_to_next_level(self) -> int:
        """Сколько опыта нужно набрать на текущем уровне для повышения."""
        return XP_PER_LEVEL * self.level

    def gain_xp(self, amount: int) -> int:
        """Начисляет опыт и повышает уровень, пока опыта хватает.

        Каждый новый уровень увеличивает максимальное и текущее здоровье,
        атаку и защиту.

        Returns:
            Сколько уровней получено.
        """
        if amount < 0:
            raise ValueError("опыт не может быть отрицательным")
        self.xp += amount
        gained = 0
        while self.xp >= self.xp_to_next_level:
            self.xp -= self.xp_to_next_level
            self.level += 1
            self.max_hp += HP_PER_LEVEL
            self.hp += HP_PER_LEVEL
            self.attack += ATTACK_PER_LEVEL
            self.defense += DEFENSE_PER_LEVEL
            gained += 1
        return gained


@dataclass(eq=False, kw_only=True)
class Mob(Entity):
    """Враждебное существо.

    Attributes:
        kind_id: Идентификатор вида из файла стиля в ``data/content/``.
        symbol: Символ на карте.
        behavior: Стратегия выбора действия; может быть обёрнута декоратором.
        xp_reward: Опыт, который получает игрок за убийство.
        sight_radius: Дальность зрения в клетках.
        replica: Моб — копия, порождённая размножением; опыта за него не дают.
        panic_threshold: Доля от ``max_hp``; ниже неё моб паникует (0 — никогда).
        regen_interval: Раз в сколько своих ходов моб восстанавливает 1 HP (0 — никогда).
        base_behavior: Исходная стратегия моба, заданная при создании.
        state: Текущее состояние: «всё ок» или «паника».
    """

    kind_id: str
    symbol: str
    behavior: MobBehavior
    xp_reward: int
    sight_radius: int
    replica: bool = False
    panic_threshold: float = 0.3
    regen_interval: int = 5
    base_behavior: MobBehavior = field(init=False)
    state: MobState = field(init=False)
    _turns_since_regen: int = field(init=False, default=0, repr=False)

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.panic_threshold < 1:
            raise ValueError("порог паники должен быть в диапазоне [0, 1)")
        if self.regen_interval < 0:
            raise ValueError("интервал восстановления не может быть отрицательным")
        self.base_behavior = self.behavior
        self.state = CalmState()

    @property
    def panic_hp(self) -> float:
        """Порог здоровья: ниже него — паника, выше — «всё ок»."""
        return self.panic_threshold * self.max_hp

    @property
    def is_panicking(self) -> bool:
        """Находится ли моб в состоянии паники."""
        return isinstance(self.state, PanicState)

    def take_damage(self, amount: int) -> None:
        """Получает урон и при необходимости меняет состояние."""
        super().take_damage(amount)
        self._update_state()

    def heal(self, amount: int) -> None:
        """Восстанавливает здоровье (не выше максимума) и при необходимости меняет состояние."""
        if amount < 0:
            raise ValueError("лечение не может быть отрицательным")
        self.hp = min(self.max_hp, self.hp + amount)
        self._update_state()

    def end_turn(self) -> None:
        """Завершает ход моба: раз в ``regen_interval`` ходов восстанавливает 1 HP."""
        if self.regen_interval == 0 or self.hp >= self.max_hp:
            self._turns_since_regen = 0
            return
        self._turns_since_regen += 1
        if self._turns_since_regen >= self.regen_interval:
            self._turns_since_regen = 0
            self.heal(1)

    def _update_state(self) -> None:
        if self.is_dead:
            return
        new_state = self.state.next_state(self)
        if new_state is not self.state:
            self.state = new_state
            self.behavior = self.behavior.with_core(new_state.strategy(self))

    def clone(self, pos: Position, *, replica: bool = False) -> "Mob":
        """Создаёт копию моба в клетке ``pos`` (паттерн «Прототип»).

        Копия получает характеристики вида, полное здоровье, нулевую энергию,
        состояние «всё ок» и собственную копию исходной стратегии — без паники
        и временных эффектов вроде оглушения.

        Args:
            pos: Клетка копии.
            replica: Копия порождена размножением: опыт за неё не начисляется.
        """
        return Mob(
            name=self.name,
            pos=pos,
            max_hp=self.max_hp,
            attack=self.attack,
            defense=self.defense,
            speed=self.speed,
            kind_id=self.kind_id,
            symbol=self.symbol,
            behavior=self.base_behavior.clone(),
            xp_reward=0 if replica else self.xp_reward,
            sight_radius=self.sight_radius,
            replica=replica,
            panic_threshold=self.panic_threshold,
            regen_interval=self.regen_interval,
        )

    @property
    def is_confused(self) -> bool:
        """Находится ли моб под эффектом оглушения."""
        return isinstance(self.behavior, ConfusedBehavior)

    def confuse(self, turns: int) -> None:
        """Оглушает моба на ``turns`` его ходов.

        Повторное оглушение не вкладывает декораторы друг в друга, а продлевает
        действие до большего из оставшегося и нового срока.
        """
        if isinstance(self.behavior, ConfusedBehavior):
            self.behavior.turns_left = max(self.behavior.turns_left, turns)
        else:
            self.behavior = ConfusedBehavior(self.behavior, turns)
