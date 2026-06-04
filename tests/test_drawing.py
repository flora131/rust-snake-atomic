from snake_game import game as game_module
from snake_game.drawing import (
    block_rect,
    rectangle_rect,
    rust_color_to_pygame,
    to_gui_coord,
    to_gui_coord_u32,
)
from snake_game.game import BORDER_COLOR, FOOD_COLOR, GAMEOVER_COLOR, Game


def test_to_gui_coord_matches_rust_block_size() -> None:
    assert to_gui_coord(20) == 500.0
    assert to_gui_coord_u32(20) == 500


def test_block_and_rectangle_geometry_matches_grid_mapping() -> None:
    assert tuple(block_rect(3, 2)) == (75, 50, 25, 25)
    assert tuple(rectangle_rect(0, 19, 20, 1)) == (0, 475, 500, 25)
    assert tuple(rectangle_rect(19, 0, 1, 20)) == (475, 0, 25, 500)


def test_rust_normalized_colors_convert_to_pygame_channels() -> None:
    assert rust_color_to_pygame((0.90, 0.49, 0.13, 1.0)) == (230, 125, 33, 255)
    assert rust_color_to_pygame((0.91, 0.30, 0.24, 0.5)) == (232, 76, 61, 128)


def test_game_draw_order_is_snake_food_borders_then_overlay(monkeypatch) -> None:
    game = Game(20, 20)
    game.is_game_over = True
    calls: list[tuple[str, object]] = []

    def draw_snake(surface: object) -> None:
        calls.append(("snake", None))

    def draw_block(color: object, x: int, y: int, surface: object) -> None:
        calls.append(("food", (color, x, y)))

    def draw_rectangle(color: object, x: int, y: int, width: int, height: int, surface: object) -> None:
        label = "overlay" if color == GAMEOVER_COLOR else "border"
        calls.append((label, (color, x, y, width, height)))

    game.snake.draw = draw_snake  # type: ignore[method-assign]
    monkeypatch.setattr(game_module, "draw_block", draw_block)
    monkeypatch.setattr(game_module, "draw_rectangle", draw_rectangle)

    game.draw(object())  # type: ignore[arg-type]

    assert [name for name, _ in calls] == [
        "snake",
        "food",
        "border",
        "border",
        "border",
        "border",
        "overlay",
    ]
    assert calls[1][1] == (FOOD_COLOR, 5, 3)
    assert calls[2][1] == (BORDER_COLOR, 0, 0, 20, 1)
    assert calls[3][1] == (BORDER_COLOR, 0, 19, 20, 1)
    assert calls[4][1] == (BORDER_COLOR, 0, 0, 1, 20)
    assert calls[5][1] == (BORDER_COLOR, 19, 0, 1, 20)
    assert calls[6][1] == (GAMEOVER_COLOR, 0, 0, 20, 20)
