import pygame

from snake_game.game import Game
from snake_game.snake import Block, Direction


def body_positions(game: Game) -> list[tuple[int, int]]:
    return [(block.x, block.y) for block in game.snake.body]


class StubRandom:
    def __init__(self, values: list[int]) -> None:
        self.values = values

    def randrange(self, start: int, stop: int) -> int:
        assert start == 1
        assert stop == 19
        return self.values.pop(0)


def test_initial_game_state_uses_rust_fixtures() -> None:
    game = Game(20, 20)

    assert game.width == 20
    assert game.height == 20
    assert game.food_exist is True
    assert (game.food_x, game.food_y) == (5, 3)
    assert game.is_game_over is False
    assert game.waiting_time == 0.0
    assert body_positions(game) == [(4, 2), (3, 2), (2, 2)]


def test_non_arrow_key_is_ignored() -> None:
    game = Game(20, 20)

    game.key_pressed(pygame.K_a)

    assert body_positions(game) == [(4, 2), (3, 2), (2, 2)]
    assert game.snake.head_direction() is Direction.RIGHT


def test_reverse_direction_key_is_ignored() -> None:
    game = Game(20, 20)

    game.key_pressed(pygame.K_LEFT)

    assert body_positions(game) == [(4, 2), (3, 2), (2, 2)]
    assert game.snake.head_direction() is Direction.RIGHT


def test_valid_arrow_key_immediately_moves_once() -> None:
    game = Game(20, 20)
    game.waiting_time = 0.19

    game.key_pressed(pygame.K_UP)

    assert game.snake.head_direction() is Direction.UP
    assert body_positions(game) == [(4, 1), (4, 2), (3, 2)]
    assert game.waiting_time == 0.0


def test_input_is_ignored_during_game_over() -> None:
    game = Game(20, 20)
    game.is_game_over = True

    game.key_pressed(pygame.K_UP)

    assert body_positions(game) == [(4, 2), (3, 2), (2, 2)]
    assert game.snake.head_direction() is Direction.RIGHT


def test_auto_move_uses_strict_greater_than_moving_period() -> None:
    game = Game(20, 20)

    game.update(0.2)
    assert body_positions(game) == [(4, 2), (3, 2), (2, 2)]
    assert game.waiting_time == 0.2

    game.update(0.000001)
    assert body_positions(game) == [(5, 2), (4, 2), (3, 2)]
    assert game.waiting_time == 0.0


def test_restart_uses_strict_greater_than_restart_time() -> None:
    game = Game(20, 20)
    game.is_game_over = True
    game.waiting_time = 0.0
    game.snake.move_forward(Direction.RIGHT)
    game.food_x = 7
    game.food_y = 7

    game.update(1.0)
    assert game.is_game_over is True
    assert body_positions(game) == [(5, 2), (4, 2), (3, 2)]

    game.update(0.000001)
    assert game.is_game_over is False
    assert game.waiting_time == 0.0
    assert (game.food_x, game.food_y) == (5, 3)
    assert body_positions(game) == [(4, 2), (3, 2), (2, 2)]


def test_border_collision_sets_game_over_and_resets_timer_without_moving() -> None:
    game = Game(20, 20)
    game.snake.body = [Block(1, 1), Block(1, 2), Block(1, 3)]
    game.snake.moving_direction = Direction.UP
    game.waiting_time = 0.25

    game.update_snake(None)

    assert game.is_game_over is True
    assert game.waiting_time == 0.0
    assert body_positions(game) == [(1, 1), (1, 2), (1, 3)]


def test_collision_checks_exclude_tail_but_not_body() -> None:
    game = Game(20, 20)
    game.snake.body = [Block(3, 2), Block(3, 3), Block(2, 3), Block(2, 2)]
    game.snake.moving_direction = Direction.LEFT

    assert game.check_if_the_snake_alive(None) is True
    assert game.check_if_the_snake_alive(Direction.DOWN) is False


def test_eating_marks_food_absent_and_restores_removed_tail() -> None:
    game = Game(20, 20)
    game.food_x = 5
    game.food_y = 2

    game.update_snake(Direction.RIGHT)

    assert game.food_exist is False
    assert body_positions(game) == [(5, 2), (4, 2), (3, 2), (2, 2)]


def test_missing_food_respawns_inside_board_avoiding_snake_except_tail() -> None:
    game = Game(20, 20, rng=StubRandom([4, 2, 6, 6]))
    game.food_exist = False

    game.update(0.0)

    assert game.food_exist is True
    assert (game.food_x, game.food_y) == (6, 6)


def test_tail_cell_is_allowed_for_food_respawn_like_rust_overlap_check() -> None:
    game = Game(20, 20, rng=StubRandom([2, 2]))
    game.food_exist = False

    game.update(0.0)

    assert game.food_exist is True
    assert (game.food_x, game.food_y) == (2, 2)
