def body_positions(subject: object) -> list[tuple[int, int]]:
    snake = getattr(subject, "snake", subject)
    return [(block.x, block.y) for block in snake.body]
