# Rust Snake

A snake game originally written in Rust, now ported to Python with pygame while keeping the Rust source as a migration reference.

<img src="screenshot.png" />

## How To Run ?

First, install Python 3.10 or newer.

Second, install the Python package and development dependencies from the project directory:

```
python -m pip install -e ".[dev]"
```

Then run the game:

```
python -m snake_game
```

You can also use the installed script:

```
rust-snake
```

The original Rust implementation is still present during the migration pass and can be run with `cargo run` if the Rust development environment is installed.

Enjoy!

## Game Controls & Rules

- Use the arrow keys on the keyboard to move the green snake.
- Press ESC to exit the window.
- Eat the orange food to make the snake stronger (or longer).
- When the snake hits the border or itself, it dies.

## TODOs

- To have a better game-over screen

## License

Copyright (c) 2016-2022 rust-snake's contributors.

rust-snake is made available under the terms of [the MIT License](LICENSE.md).
