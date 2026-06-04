import pytest

from helpers import body_positions

from snake_game.snake import Block, Direction, MissingRemovedTailError, Snake


def test_direction_opposite_mappings() -> None:
    assert Direction.UP.opposite() is Direction.DOWN
    assert Direction.DOWN.opposite() is Direction.UP
    assert Direction.LEFT.opposite() is Direction.RIGHT
    assert Direction.RIGHT.opposite() is Direction.LEFT


def test_initial_snake_body_order_head_to_tail() -> None:
    snake = Snake(2, 2)

    assert snake.head_direction() is Direction.RIGHT
    assert snake.head_position() == (4, 2)
    assert body_positions(snake) == [(4, 2), (3, 2), (2, 2)]
    assert snake.last_removed_block is None


def test_next_head_position_for_each_direction_does_not_mutate() -> None:
    snake = Snake(2, 2)

    assert snake.next_head_position(Direction.UP) == (4, 1)
    assert snake.next_head_position(Direction.DOWN) == (4, 3)
    assert snake.next_head_position(Direction.LEFT) == (3, 2)
    assert snake.next_head_position(Direction.RIGHT) == (5, 2)
    assert body_positions(snake) == [(4, 2), (3, 2), (2, 2)]
    assert snake.head_direction() is Direction.RIGHT


def test_move_forward_pushes_new_head_pops_tail_and_records_removed() -> None:
    snake = Snake(2, 2)

    snake.move_forward(Direction.UP)

    assert snake.head_direction() is Direction.UP
    assert body_positions(snake) == [(4, 1), (4, 2), (3, 2)]
    assert snake.last_removed_block == Block(2, 2)


def test_restore_last_removed_grows_by_reappending_tail() -> None:
    snake = Snake(2, 2)
    snake.move_forward(Direction.RIGHT)

    snake.restore_last_removed()

    assert body_positions(snake) == [(5, 2), (4, 2), (3, 2), (2, 2)]


def test_restore_last_removed_without_removed_tail_raises_domain_error() -> None:
    snake = Snake(2, 2)

    with pytest.raises(MissingRemovedTailError) as exc_info:
        snake.restore_last_removed()

    assert isinstance(exc_info.value, RuntimeError)


def test_is_overlap_except_tail_excludes_only_tail() -> None:
    snake = Snake(2, 2)

    assert snake.is_overlap_except_tail(4, 2) is True
    assert snake.is_overlap_except_tail(3, 2) is True
    assert snake.is_overlap_except_tail(2, 2) is False
    assert snake.is_overlap_except_tail(10, 10) is False
