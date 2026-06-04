"""Entrypoint ported from src/main.rs."""

from __future__ import annotations

import pygame

from snake_game.drawing import rust_color_to_pygame, to_gui_coord_u32
from snake_game.game import Game

BACK_COLOR = rust_color_to_pygame((0.204, 0.286, 0.369, 1.0))
DISPLAY_FLAGS = pygame.SCALED


def main() -> None:
    width, height = 20, 20

    pygame.init()
    window = pygame.display.set_mode(
        (to_gui_coord_u32(width), to_gui_coord_u32(height)),
        flags=DISPLAY_FLAGS,
        vsync=1,
    )
    pygame.display.set_caption("Rust Snake")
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
                        game.key_pressed(event.key)

            window.fill(BACK_COLOR)
            game.draw(window)
            pygame.display.flip()

            delta_time = clock.tick(60) / 1000.0
            game.update(delta_time)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
