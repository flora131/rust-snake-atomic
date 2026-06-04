"""Drawing helpers ported from src/drawing.rs."""

from __future__ import annotations

from collections.abc import Sequence

import pygame

BLOCK_SIZE = 25.0
Color = tuple[int, int, int] | tuple[int, int, int, int]


def to_gui_coord(game_coord: int) -> float:
    return float(game_coord) * BLOCK_SIZE


def to_gui_coord_u32(game_coord: int) -> int:
    return int(to_gui_coord(game_coord))


def rust_color_to_pygame(color: Sequence[float]) -> Color:
    converted = tuple(max(0, min(255, round(component * 255))) for component in color)
    if len(converted) == 4:
        return converted  # type: ignore[return-value]
    return converted[:3]  # type: ignore[return-value]


def block_rect(x: int, y: int) -> pygame.Rect:
    return pygame.Rect(to_gui_coord(x), to_gui_coord(y), BLOCK_SIZE, BLOCK_SIZE)


def rectangle_rect(start_x: int, start_y: int, width: int, height: int) -> pygame.Rect:
    return pygame.Rect(
        to_gui_coord(start_x),
        to_gui_coord(start_y),
        BLOCK_SIZE * float(width),
        BLOCK_SIZE * float(height),
    )


# Backward-compatible aliases for the Rust typo retained during cleanup.
rectange_rect = rectangle_rect


def draw_block(color: Color, x: int, y: int, surface: pygame.Surface) -> None:
    pygame.draw.rect(surface, color, block_rect(x, y))


def draw_rectangle(
    color: Color,
    start_x: int,
    start_y: int,
    width: int,
    height: int,
    surface: pygame.Surface,
) -> None:
    rect = rectangle_rect(start_x, start_y, width, height)
    if len(color) == 4 and color[3] < 255:
        overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
        overlay.fill(color)
        surface.blit(overlay, rect.topleft)
        return
    pygame.draw.rect(surface, color, rect)


draw_rectange = draw_rectangle
