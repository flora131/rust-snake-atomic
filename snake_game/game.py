"""Game aggregate/state machine ported from src/game.rs."""

from __future__ import annotations

import random
from typing import Protocol

import pygame

from snake_game.drawing import draw_block, draw_rectange, rust_color_to_pygame
from snake_game.snake import Direction, Snake

FOOD_COLOR = rust_color_to_pygame((0.90, 0.49, 0.13, 1.0))
BORDER_COLOR = rust_color_to_pygame((0.741, 0.765, 0.78, 1.0))
GAMEOVER_COLOR = rust_color_to_pygame((0.91, 0.30, 0.24, 0.5))

MOVING_PERIOD = 0.2  # in second
RESTART_TIME = 1.0  # in second


class RandomRange(Protocol):
    def randrange(self, start: int, stop: int) -> int: ...


class Game:
    def __init__(self, width: int, height: int, rng: RandomRange | None = None) -> None:
        self.snake = Snake(2, 2)

        # Food
        self.food_exist = True
        self.food_x = 5
        self.food_y = 3

        # Game Space
        self.width = width
        self.height = height

        # Game state
        self.is_game_over = False
        # When the game is running, it represents the waiting time from the previous moving
        # When the game is over, it represents the waiting time from the end of the game
        self.waiting_time = 0.0
        self.rng = rng if rng is not None else random.Random()

    def key_pressed(self, key: int) -> None:
        if self.is_game_over:
            return

        if key == pygame.K_UP:
            requested_direction = Direction.UP
        elif key == pygame.K_DOWN:
            requested_direction = Direction.DOWN
        elif key == pygame.K_LEFT:
            requested_direction = Direction.LEFT
        elif key == pygame.K_RIGHT:
            requested_direction = Direction.RIGHT
        else:
            # Ignore other keys
            return

        if requested_direction == self.snake.head_direction().opposite():
            return

        # Check if the snake hits the border
        self.update_snake(requested_direction)

    def draw(self, surface: pygame.Surface) -> None:
        self.snake.draw(surface)

        # Draw the food
        if self.food_exist:
            draw_block(FOOD_COLOR, self.food_x, self.food_y, surface)

        # Draw the border
        draw_rectange(BORDER_COLOR, 0, 0, self.width, 1, surface)
        draw_rectange(BORDER_COLOR, 0, self.height - 1, self.width, 1, surface)
        draw_rectange(BORDER_COLOR, 0, 0, 1, self.height, surface)
        draw_rectange(BORDER_COLOR, self.width - 1, 0, 1, self.height, surface)

        # Draw a game-over rectangle
        if self.is_game_over:
            draw_rectange(GAMEOVER_COLOR, 0, 0, self.width, self.height, surface)

    def update(self, delta_time: float) -> None:
        self.waiting_time += delta_time

        # If the game is over
        if self.is_game_over:
            if self.waiting_time > RESTART_TIME:
                self.restart()
            return

        # Check if the food still exists
        if not self.food_exist:
            self.add_food()

        # Move the snake
        if self.waiting_time > MOVING_PERIOD:
            self.update_snake(None)

    def check_eating(self) -> None:
        head_x, head_y = self.snake.head_position()
        if self.food_exist and self.food_x == head_x and self.food_y == head_y:
            self.food_exist = False
            self.snake.restore_last_removed()

    def check_if_the_snake_alive(self, dir: Direction | None) -> bool:
        next_x, next_y = self.snake.next_head_position(dir)

        # Check if the snake hits itself
        if self.snake.is_overlap_except_tail(next_x, next_y):
            return False

        # Check if the snake overlaps with the border
        return next_x > 0 and next_y > 0 and next_x < self.width - 1 and next_y < self.height - 1

    def add_food(self) -> None:
        # Decide the position of the new food
        new_x = self.rng.randrange(1, self.width - 1)
        new_y = self.rng.randrange(1, self.height - 1)
        while self.snake.is_overlap_except_tail(new_x, new_y):
            new_x = self.rng.randrange(1, self.width - 1)
            new_y = self.rng.randrange(1, self.height - 1)

        # Add the new food
        self.food_x = new_x
        self.food_y = new_y
        self.food_exist = True

    def update_snake(self, dir: Direction | None) -> None:
        if self.check_if_the_snake_alive(dir):
            self.snake.move_forward(dir)
            self.check_eating()
        else:
            self.is_game_over = True
        self.waiting_time = 0.0

    def restart(self) -> None:
        self.snake = Snake(2, 2)
        self.waiting_time = 0.0
        self.food_exist = True
        self.food_x = 5
        self.food_y = 3
        self.is_game_over = False
