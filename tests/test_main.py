import pygame

from snake_game import __main__ as main_module
from snake_game.snake import Direction


def test_direction_from_key_maps_arrow_keys_and_ignores_others() -> None:
    assert main_module.direction_from_key(pygame.K_UP) is Direction.UP
    assert main_module.direction_from_key(pygame.K_DOWN) is Direction.DOWN
    assert main_module.direction_from_key(pygame.K_LEFT) is Direction.LEFT
    assert main_module.direction_from_key(pygame.K_RIGHT) is Direction.RIGHT
    assert main_module.direction_from_key(pygame.K_a) is None
    assert main_module.direction_from_key(pygame.K_ESCAPE) is None


def test_create_window_requests_scaled_surface_vsync_and_title(monkeypatch) -> None:
    window = object()
    calls: dict[str, object] = {}

    def set_mode(size: tuple[int, int], *, flags: int = 0, vsync: int = 0) -> object:
        calls["size"] = size
        calls["flags"] = flags
        calls["vsync"] = vsync
        return window

    def set_caption(title: str) -> None:
        calls["title"] = title

    monkeypatch.setattr(main_module.pygame.display, "set_mode", set_mode)
    monkeypatch.setattr(main_module.pygame.display, "set_caption", set_caption)

    assert main_module.create_window(20, 20) is window
    assert calls == {
        "size": (500, 500),
        "flags": pygame.SCALED,
        "vsync": 1,
        "title": "Rust Snake",
    }
