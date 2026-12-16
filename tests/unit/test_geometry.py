import dataclasses

import pytest
from hypothesis import given
from hypothesis import strategies as st

from roguelike.domain.geometry import Direction, Position

coords = st.integers(min_value=-10_000, max_value=10_000)


@pytest.mark.parametrize(
    ("direction", "expected"),
    [
        (Direction.UP, Position(3, 4)),
        (Direction.DOWN, Position(3, 6)),
        (Direction.LEFT, Position(2, 5)),
        (Direction.RIGHT, Position(4, 5)),
    ],
)
def test_shifted_moves_one_cell(direction: Direction, expected: Position) -> None:
    assert Position(3, 5).shifted(direction) == expected


def test_position_is_immutable() -> None:
    pos = Position(1, 2)
    with pytest.raises(dataclasses.FrozenInstanceError):
        pos.x = 10  # type: ignore[misc]


def test_position_is_hashable() -> None:
    items = {Position(1, 2): "кирка"}
    assert items[Position(1, 2)] == "кирка"


@given(x=coords, y=coords, direction=st.sampled_from(Direction))
def test_shift_is_reversible(x: int, y: int, direction: Direction) -> None:
    opposite = {
        Direction.UP: Direction.DOWN,
        Direction.DOWN: Direction.UP,
        Direction.LEFT: Direction.RIGHT,
        Direction.RIGHT: Direction.LEFT,
    }[direction]
    start = Position(x, y)
    assert start.shifted(direction).shifted(opposite) == start
