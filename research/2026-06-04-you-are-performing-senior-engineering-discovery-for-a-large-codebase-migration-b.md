## 1. Executive answer

This repo is a **small Rust desktop Snake game**, not a service. The migration is a **literal Rust→Python port** of a single local GUI loop.

**Source stack**
- Rust/Cargo
- `piston_window` + `rand`
- Main runtime in `src/main.rs`
- Game logic in `src/game.rs`, `src/snake.rs`
- Rendering geometry in `src/drawing.rs`

**Target stack**
- Python desktop game/package
- GUI library still **undecided** (`pygame` / `pyglet` / `arcade` remain candidates)
- Start with behavior parity; cleanup later

**Must-preserve first-pass behavior**
- 20×20 board, 25px cells, 500×500 window
- title: `Rust Snake`
- arrow keys only; ESC exits
- immediate move on valid key press
- strict `> 0.2s` auto-move and `> 1.0s` restart
- initial/restart food at `(5,3)`
- initial snake head at `(4,2)` with body extending right
- tail-excluding collision checks
- draw order: snake → food → borders → overlay

**Durable handoff artifact**
- `research/migration_inventory.md`

## 2. Architecture / behavior findings

### Runtime boundary
- Single local desktop process only
- No routing, API, auth, session, persistence, jobs, DBs, or deployment stack found
- Evidence: `src/main.rs`, `src/game.rs`, `src/snake.rs`, repo scans in partitions 13/12

### File-by-file migration map
- `Cargo.toml` → `pyproject.toml` / Python dependency manifest
- `Cargo.lock` → Python lockfile or pinned requirements
- `src/main.rs` → Python entrypoint (`main.py` or `package/__main__.py`)
- `src/game.rs` → `game.py`
- `src/snake.rs` → `snake.py`
- `src/drawing.rs` → `drawing.py` / renderer adapter
- `README.md` → Python install/run docs
- `.gitignore` → Python caches/venv/build artifacts
- `screenshot.png` → visual parity reference

### Major component behavior
- **Main loop (`src/main.rs`)**  
  Handles `press_args()` first, then `draw_2d()`, then `update()`. ESC is handled by window config. Vsync is enabled.
- **Game state (`src/game.rs`)**  
  Owns timers, food, game-over, restart, collision, and immediate-move-on-keypress behavior.
- **Snake model (`src/snake.rs`)**  
  Linked-list body with **front=head**, tail growth via restoring last removed tail, `Direction::opposite()` blocks reversals.
- **Rendering (`src/drawing.rs`)**  
  Single geometry source: `BLOCK_SIZE = 25.0`, with grid→pixel helpers and rectangle rendering. Borders are four 1-cell walls.
- **Visual contract (`README.md`, `screenshot.png`)**  
  Dark blue background, green snake, orange food, gray border, translucent red overlay.

### Literal-translation hazards
- Strict `>` timing must remain strict; `>=` would change gameplay.
- Tail-excluding collision is intentional; moving into the vacated tail cell is legal.
- Food respawn is deferred until later update, not immediate on eat.
- Event ordering is fragile across Python GUI frameworks.
- Snake body orientation matters; head must stay at the front.

### Validation strategy
Current Rust validation observed:
- `cargo build` ✅
- `cargo test` ✅ but `0 tests`
- `cargo fmt --check` ❌ existing style drift
- `cargo clippy -- -D warnings` ❌ existing style warnings

Python should add:
- pure unit tests for snake/game logic
- deterministic RNG/food fixtures
- optional headless GUI smoke test
- manual visual compare to `screenshot.png`

## 3. Evidence by partition

- **Partition 1: stack/layout**  
  Confirms Rust/Cargo source stack, no Python scaffold yet, and `research/migration_inventory.md` as canonical artifact.
- **Partition 2: runtime boundary/game loop**  
  Confirms input → draw → update order, window title, size, vsync, ESC behavior.
- **Partition 3: input contract**  
  Confirms arrow-only input, reverse rejection, immediate move on keypress, game-over input lock.
- **Partition 4: game state machine**  
  Confirms timing thresholds, restart behavior, food lifecycle, collision sequencing.
- **Partition 5: snake model**  
  Confirms head/tail ordering, movement/pop/push semantics, growth restoration, tail-excluding overlap.
- **Partition 6: collision/boundary behavior**  
  Confirms interior-only walls, self-collision rules, legal move into vacated tail cell.
- **Partition 7: food/RNG**  
  Confirms fixed initial food `(5,3)`, interior-only spawn, retry-until-free, need for deterministic tests.
- **Partition 8: rendering geometry**  
  Confirms `BLOCK_SIZE = 25.0`, 500×500 window, border rectangle layout, draw order.
- **Partition 9: visual contract**  
  Confirms palette and screenshot-based parity target.
- **Partition 10: README contract**  
  Confirms user docs must preserve gameplay, replace Rust install/run instructions.
- **Partition 11: validation strategy**  
  Confirms build/test baseline, no existing behavior tests, Python parity tests required.
- **Partition 12: ops/deployment**  
  Confirms desktop-only runtime; no Docker/CI/Makefile/service manifests.
- **Partition 13: negative external contracts**  
  Confirms no routing/APIs/auth/sessions/persistence/jobs/generated server code.
- **Partition 14: fork governance**  
  Confirms PRs must target `flora131/rust-snake-atomic`, not upstream.
- **Partition 15: Rust retirement plan**  
  Confirms archive/remove Rust artifacts only after Python parity is accepted.
- **Partition 16: summary**  
  Reinforces the same canonical inventory and literal-pass constraints.

## 4. Risks and unknowns

- Python GUI stack not chosen yet
- No tests exist today, so parity safety net must be created from scratch
- Visual parity is manual unless a headless pixel test is added
- Event-loop/timing semantics may differ across Python frameworks
- `draw_rectange` typo exists in Rust; rename only after parity

## 5. Recommended next steps

1. Choose the Python GUI/game library.
2. Create Python package skeleton and entrypoint.
3. Port `snake.rs` first with unit tests.
4. Port `game.rs` next, preserving timing/collision exactly.
5. Port rendering geometry and event loop.
6. Add deterministic food/RNG tests.
7. Update README and `.gitignore`.
8. Keep Rust artifacts until Python parity is proven.
9. Open PRs against `rust-snake-atomic` only.