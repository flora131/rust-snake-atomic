"""Entrypoint ported from src/main.rs."""

from __future__ import annotations

import pygame

from snake_game.drawing import rust_color_to_pygame, to_gui_coord_u32
from snake_game.game import Game
from snake_game.snake import Direction

BACK_COLOR = rust_color_to_pygame((0.204, 0.286, 0.369, 1.0))
DISPLAY_FLAGS = pygame.SCALED


KEY_DIRECTIONS: dict[int, Direction] = {
    pygame.K_UP: Direction.UP,
    pygame.K_DOWN: Direction.DOWN,
    pygame.K_LEFT: Direction.LEFT,
    pygame.K_RIGHT: Direction.RIGHT,
}


def direction_from_key(key: int) -> Direction | None:
    return KEY_DIRECTIONS.get(key)


def create_window(width: int, height: int) -> pygame.Surface:
    window = pygame.display.set_mode(
        (to_gui_coord_u32(width), to_gui_coord_u32(height)),
        flags=DISPLAY_FLAGS,
        vsync=1,
    )
    pygame.display.set_caption("Rust Snake")
    return window


def main() -> None:
    width, height = 20, 20

    pygame.init()
    window = create_window(width, height)
    clock = pygame.time.Clock()

    game = Game(width, height)
    running = True

    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    else:
                        direction = direction_from_key(event.key)
                        if direction is not None:
                            game.request_direction(direction)

            window.fill(BACK_COLOR)
            game.draw(window)
            pygame.display.flip()

            delta_time = clock.tick(60) / 1000.0
            game.update(delta_time)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
