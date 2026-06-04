"""Snake model ported from src/snake.rs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pygame

from snake_game.drawing import draw_block, rust_color_to_pygame

SNAKE_COLOR = rust_color_to_pygame((0.18, 0.80, 0.44, 1.0))


class Direction(Enum):
    UP = "Up"
    DOWN = "Down"
    LEFT = "Left"
    RIGHT = "Right"

    def opposite(self) -> "Direction":
        if self is Direction.UP:
            return Direction.DOWN
        if self is Direction.DOWN:
            return Direction.UP
        if self is Direction.LEFT:
            return Direction.RIGHT
        return Direction.LEFT


@dataclass
class Block:
    x: int
    y: int


class Snake:
    def __init__(self, init_x: int, init_y: int) -> None:
        self.moving_direction = Direction.RIGHT
        self.body = [
            Block(init_x + 2, init_y),
            Block(init_x + 1, init_y),
            Block(init_x, init_y),
        ]
        self.last_removed_block: Block | None = None

    def draw(self, surface: pygame.Surface) -> None:
        for block in self.body:
            draw_block(SNAKE_COLOR, block.x, block.y, surface)

    def move_forward(self, dir: Direction | None) -> None:
        # Change moving direction
        if dir is not None:
            self.moving_direction = dir

        # Retrieve the position of the head block
        head_x, head_y = self.head_position()

        # The snake moves
        if self.moving_direction is Direction.UP:
            new_block = Block(head_x, head_y - 1)
        elif self.moving_direction is Direction.DOWN:
            new_block = Block(head_x, head_y + 1)
        elif self.moving_direction is Direction.LEFT:
            new_block = Block(head_x - 1, head_y)
        else:
            new_block = Block(head_x + 1, head_y)

        self.body.insert(0, new_block)
        self.last_removed_block = self.body.pop()

    def head_position(self) -> tuple[int, int]:
        head_block = self.body[0]
        return head_block.x, head_block.y

    def head_direction(self) -> Direction:
        return self.moving_direction

    def next_head_position(self, dir: Direction | None) -> tuple[int, int]:
        # Retrieve the position of the head block
        head_x, head_y = self.head_position()

        # Get moving direction
        moving_dir = self.moving_direction
        if dir is not None:
            moving_dir = dir

        # The snake moves
        if moving_dir is Direction.UP:
            return head_x, head_y - 1
        if moving_dir is Direction.DOWN:
            return head_x, head_y + 1
        if moving_dir is Direction.LEFT:
            return head_x - 1, head_y
        return head_x + 1, head_y

    def restore_last_removed(self) -> None:
        if self.last_removed_block is None:
            raise RuntimeError("last_removed_block is None")
        self.body.append(Block(self.last_removed_block.x, self.last_removed_block.y))

    def is_overlap_except_tail(self, x: int, y: int) -> bool:
        checked = 0
        for block in self.body:
            if x == block.x and y == block.y:
                return True

            # For excluding the tail
            checked += 1
            if checked == len(self.body) - 1:
                break
        return False
