"""Snake model ported from src/snake.rs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pygame

from snake_game.drawing import draw_block, rust_color_to_pygame

SNAKE_COLOR = rust_color_to_pygame((0.18, 0.80, 0.44, 1.0))


class MissingRemovedTailError(RuntimeError):
    """Raised when growth is requested before a tail has been removed."""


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
        new_block = self._next_head_block(dir)
        if dir is not None:
            self.moving_direction = dir

        self.body.insert(0, new_block)
        self.last_removed_block = self.body.pop()

    def head_position(self) -> tuple[int, int]:
        head_block = self.body[0]
        return head_block.x, head_block.y

    def head_direction(self) -> Direction:
        return self.moving_direction

    def next_head_position(self, dir: Direction | None) -> tuple[int, int]:
        next_head = self._next_head_block(dir)
        return next_head.x, next_head.y

    def _next_head_block(self, dir: Direction | None) -> Block:
        head_x, head_y = self.head_position()
        moving_dir = dir if dir is not None else self.moving_direction

        if moving_dir is Direction.UP:
            return Block(head_x, head_y - 1)
        if moving_dir is Direction.DOWN:
            return Block(head_x, head_y + 1)
        if moving_dir is Direction.LEFT:
            return Block(head_x - 1, head_y)
        return Block(head_x + 1, head_y)

    def restore_last_removed(self) -> None:
        if self.last_removed_block is None:
            raise MissingRemovedTailError("last_removed_block is None")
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
