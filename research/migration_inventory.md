# Rust → Python Migration Inventory

## Migration charter

- Migrate the game from Rust to Python.
- Open all PRs against this fork/repo: `rust-snake-atomic` (`git remote -v` shows `https://github.com/flora131/rust-snake-atomic.git`), not upstream.
- First pass should be a literal behavior-preserving translation. Idiomatic Python cleanup should follow only after parity tests and manual gameplay checks pass.

## Evidence gathered

Commands run from `/Users/norinlavaee/rust-snake-atomic`:

- `find . -maxdepth 3 -type f | sort`
- `for f in Cargo.toml README.md src/main.rs src/game.rs src/snake.rs src/drawing.rs .gitignore; do nl -ba "$f"; done`
- `grep -RInE 'route|api|auth|oauth|jwt|session|sql|sqlite|postgres|mysql|redis|queue|cron|job|spawn|thread|tokio|actix|axum|rocket|warp|hyper|serde|save|load' src || true`
- `find . -maxdepth 4 \( -path './target' -o -path './.git' \) -prune -o \( -name '.github' -o -name '*.yml' -o -name '*.yaml' -o -name 'Dockerfile' -o -name 'docker-compose*' -o -name 'Makefile' -o -name 'Procfile' -o -name '*.service' -o -name 'package.json' -o -name 'pyproject.toml' -o -name 'requirements*.txt' \) -print | sort`
- `cargo metadata --no-deps --format-version 1`
- `cargo build`
- `cargo test`
- `cargo fmt --check`
- `cargo clippy -- -D warnings`
- `git remote -v`, `git branch --show-current`, `git status --short`

Specialist research artifacts used for synthesis:

- `/tmp/atomic-subagents-uid-501/chain-runs/8165b488/parallel-0/0-codebase-locator/migration-research/where-it-lives.md`
- `/tmp/atomic-subagents-uid-501/chain-runs/8165b488/parallel-0/1-codebase-analyzer/migration-research/how-it-works.md`
- `/tmp/atomic-subagents-uid-501/chain-runs/8165b488/parallel-0/2-codebase-pattern-finder/migration-research/patterns-and-hazards.md`
- `/tmp/atomic-subagents-uid-501/chain-runs/8165b488/parallel-0/3-codebase-research-locator/migration-research/prior-research.md`

## Executive orientation

This repository is a small Rust binary crate for a local desktop Snake game. It is not a web service and does not have routing, APIs, auth, sessions, authorization, persistence, queues, background workers, deployment manifests, or CI configuration in the application tree.

The source stack is:

- Rust binary package `rust-snake` (`Cargo.toml:1-4`).
- Default Rust 2015 edition because no edition is set (`cargo metadata --no-deps`; `cargo build`/`cargo test` warning).
- `piston_window = "0.123.0"` for window creation, events, input, and 2D drawing (`Cargo.toml:6-8`, `src/main.rs:20-48`).
- `rand = "0.8"` for runtime food placement (`Cargo.toml:7-8`, `src/game.rs:5`, `src/game.rs:132-140`).

The likely target stack is a single-process Python desktop game using a Python game/windowing library such as `pygame`, `pyglet`, or `arcade`; the exact library is not specified by the charter and should be decided before implementation. The target should preserve the same runtime boundary: one local GUI process, keyboard input, timer/update loop, rectangle rendering, in-memory game state, no server or persistent store.

## Runtime boundaries and external contracts

| Area | Current evidence | Migration implication |
|---|---|---|
| Process entry | `main()` is the only app entry point (`src/main.rs:16-51`). | Target should have one Python entry point, e.g. `main.py` or `snake_game/__main__.py`. |
| Window/input | `WindowSettings::new("Rust Snake", [to_gui_coord_u32(width), to_gui_coord_u32(height)]).exit_on_esc(true)` and event loop on `window.next()` (`src/main.rs:20-33`). Keyboard events use `event.press_args()` (`src/main.rs:35-38`). | Preserve window title, size, ESC exit, and press-only arrow-key input. |
| Rendering | `window.draw_2d` clears background, then `game.draw` renders snake, food, borders, overlay (`src/main.rs:40-44`, `src/game.rs:70-87`). | Preserve draw order and rectangle coordinates. |
| Timing/update | `event.update(|arg| game.update(arg.dt))` passes delta seconds (`src/main.rs:46-49`). `Game` uses strict `>` comparisons for `0.2s` movement and `1.0s` restart (`src/game.rs:90-108`). | Python loop must use elapsed seconds and preserve threshold semantics before later fixed-step cleanup. |
| Randomness | `rand::thread_rng().gen_range(1..(width - 1))` / height equivalent (`src/game.rs:132-140`). | Python should generate inclusive lower/exclusive upper values matching Rust range: cells `1..width-2` and `1..height-2`. |
| State | `Game` and `Snake` keep all state in memory (`src/game.rs:15-31`, `src/snake.rs:34-38`). | No database or save file should be introduced in first pass. |
| User-facing docs | README says run via `cargo run`, arrow-key controls, orange food, border/self death (`README.md:7-23`). | README should be updated to Python run/install commands while preserving rules text. |

## Explicit subsystem inventory

| Subsystem | Present? | Evidence / notes | Target-stack translation |
|---|---:|---|---|
| Routing / HTTP APIs | No | No web framework files. Grep for route/API/server terms in `src/` found no handlers or server code. | Do not create API surfaces in literal migration. |
| Data models | Yes, in-memory only | `Game` fields (`src/game.rs:15-31`), `Direction`, `Block`, `Snake` (`src/snake.rs:12-38`). | Translate to Python `Enum`/`dataclass`/list or `deque`; preserve ordering/semantics. |
| Persistence | No | Grep for SQL/db/save/load terms found no application persistence. | No DB/filesystem state in first pass. |
| Auth / sessions | No | No login/token/session/auth symbols; local keyboard game. | No auth/session concepts needed. |
| Authorization | No | No users/roles/permissions; single-player local app. | Not applicable. |
| Config | Minimal source constants | Board size in `src/main.rs:17`; colors/timing in `src/main.rs:14`, `src/game.rs:8-13`, `src/drawing.rs:7`; package metadata in `Cargo.toml`. | Keep constants in code initially; move to config later only after parity. |
| Build tooling | Yes, Cargo | `Cargo.toml`, `Cargo.lock`, `.gitignore` ignores `target`; README run command `cargo run`. | Add Python packaging (`pyproject.toml` or simple requirements) and lock policy after choosing library. |
| Tests | No meaningful tests | `cargo test` builds and reports `running 0 tests`. No `*test*`/`*spec*` files found. | Add Python unit tests during migration; they become primary parity guard. |
| Deployment / CI | No | No `.github/`, YAML, Dockerfile, Makefile, Procfile, service manifests found. | Add CI only if desired; not required for literal game port. |
| Background jobs | No | Grep only matched `thread_rng` in `src/game.rs`; foreground Piston loop only. | Do not add workers/schedulers. |
| External integrations | Windowing/graphics/RNG only | `piston_window`; `rand`; OS GUI/input via transitive deps. | Target library substitutes for Piston; Python RNG for food. |
| Fixtures / assets | `screenshot.png` | Root screenshot is a visual baseline (`README.md:5`). | Keep as visual reference; optionally rename/copy into docs. |
| Generated code / artifacts | `Cargo.lock`, `target/` | `Cargo.lock` says generated (`Cargo.lock:1-3`); `target/` is ignored by `.gitignore:1`. | Do not hand-edit generated locks; ignore Python caches/build outputs. |

## Current behavior deep map

### Entry/event loop (`src/main.rs`)

- Imports Piston and local modules (`src/main.rs:1-12`).
- Background color constant is `[0.204, 0.286, 0.369, 1.0]` (`src/main.rs:14`).
- Board dimensions are hardcoded to `(20, 20)` (`src/main.rs:17`).
- Window title is `Rust Snake`; pixel size is `20 * 25 = 500` square via `to_gui_coord_u32` (`src/main.rs:20-21`, `src/drawing.rs:7-15`).
- ESC closes the window (`src/main.rs:20-21`); vsync is enabled (`src/main.rs:23-24`).
- Event loop order per Piston event: handle keyboard press, draw, then update (`src/main.rs:33-49`).

Literal translation hazards:

- Some Python frameworks call update before draw, or poll input differently. First pass should intentionally preserve the observed order where possible, especially key press causing immediate movement before draw/update.
- The Rust code forwards only keyboard press events, not key release/held state.

### Game aggregate/state machine (`src/game.rs`)

- `Game` owns `Snake`, food existence/position, board width/height, game-over flag, and `waiting_time` (`src/game.rs:15-31`).
- Initial state: snake at `Snake::new(2, 2)`, food exists at `(5, 3)`, `waiting_time = 0.0`, `is_game_over = false` (`src/game.rs:35-45`).
- Input while game-over is ignored (`src/game.rs:48-51`).
- Arrow keys map to directions; non-arrow keys return without action (`src/game.rs:53-60`).
- Immediate 180-degree reversal is rejected (`src/game.rs:62-64`).
- Valid arrow press immediately calls `update_snake(Some(dir))`, so pressing an arrow changes direction and advances one cell immediately (`src/game.rs:66-67`).
- Draw order: snake, food, top/bottom/left/right borders, translucent game-over overlay (`src/game.rs:70-87`).
- `update(delta_time)` accumulates time (`src/game.rs:90-91`). If game-over and `waiting_time > 1.0`, it restarts (`src/game.rs:93-99`). If active and no food exists, it adds food before movement (`src/game.rs:101-104`). If active and `waiting_time > 0.2`, it advances snake automatically (`src/game.rs:106-108`).
- Eating checks current head against food; if matched, marks food absent and restores removed tail (`src/game.rs:112-117`).
- Collision checks next head against snake except tail, then strict inner-board bounds: `next_x > 0 && next_y > 0 && next_x < width - 1 && next_y < height - 1` (`src/game.rs:120-130`).
- New food loops until it finds a non-overlapping inner-board coordinate (`src/game.rs:132-146`).
- `update_snake` resets `waiting_time = 0.0` after both successful movement and game-over collision (`src/game.rs:149-156`).
- Restart restores the same initial snake/food/timer/game-over values (`src/game.rs:159-166`).

Literal translation hazards:

- The comparisons are strict `>`, not `>=`.
- Missing-food respawn happens on the update following eating, not inside `check_eating` itself.
- Collision tests exclude the current tail; this permits moving into the square vacated by the tail on the same move.
- A key press can cause movement more frequently than the automatic `0.2s` tick.

### Snake model (`src/snake.rs`)

- `Direction` variants are `Up`, `Down`, `Left`, `Right`; `opposite()` maps each to its reverse (`src/snake.rs:12-25`).
- `Block` is a private `(x, y)` segment (`src/snake.rs:28-32`).
- `Snake` stores `moving_direction`, `body: LinkedList<Block>`, and `last_removed_block` (`src/snake.rs:34-38`).
- `Snake::new(2,2)` creates body in front-to-back order: `(4,2)` head, `(3,2)`, `(2,2)` tail, direction `Right`, no last removed block (`src/snake.rs:41-60`).
- `draw` emits one block rectangle per body segment (`src/snake.rs:63-67`).
- `move_forward(Some(dir))` updates direction, calculates new head, `push_front`s it, `pop_back`s tail, and stores removed tail for possible growth (`src/snake.rs:69-100`).
- `head_position` unwraps the front block (`src/snake.rs:103-105`).
- `next_head_position` computes without mutating state (`src/snake.rs:112-129`).
- `restore_last_removed` clones and re-appends the last removed tail (`src/snake.rs:132-134`).
- `is_overlap_except_tail` checks body cells until `len - 1`, intentionally excluding tail (`src/snake.rs:137-150`).

Literal translation hazards:

- Python list/deque orientation must keep index/front as the head and append/back as the tail, or all movement/collision semantics invert.
- Growth relies on the last removed tail from the immediately preceding movement. Calling restore before any movement would panic in Rust; do not silently alter first-pass control flow.
- Tail exclusion is behavior, not an optimization.

### Drawing geometry (`src/drawing.rs`)

- `BLOCK_SIZE = 25.0` (`src/drawing.rs:7`).
- Logical-to-pixel mapping is `game_coord * 25.0`; window dimensions cast to `u32` (`src/drawing.rs:9-15`).
- `draw_block` draws `[x*25, y*25, 25, 25]` (`src/drawing.rs:17-23`).
- `draw_rectange` (misspelled) draws grid-aligned rectangles with dimensions multiplied by `25` (`src/drawing.rs:25-31`).

Literal translation hazards:

- Border rectangles are full-cell-thick blocks occupying coordinates `x=0`, `x=width-1`, `y=0`, `y=height-1`.
- Colors are normalized RGBA floats in Rust/Piston; Python framework may expect `0..255` integers.

## File-by-file migration map

| Legacy/source path | Likely target path | Current behavior / dependencies | Behavior-preserving translation considerations | Validation strategy | Risk | Sequencing |
|---|---|---|---|---|---:|---|
| `Cargo.toml` | `pyproject.toml` and/or `requirements.txt` | Package `rust-snake`; deps `piston_window`, `rand` (`Cargo.toml:1-8`). | Choose Python game library intentionally; record exact dependency versions. | `python -m pip install -e .` or equivalent; `python -m pytest`. | Medium | First, because stack/layout decisions unblock code. |
| `Cargo.lock` | Python lock file if used (`uv.lock`, `poetry.lock`, etc.) | Generated Cargo dependency lock (`Cargo.lock:1-3`). | Do not hand-edit generated lock; regenerate via chosen Python tool. | Reinstall from lock in clean env. | Low | After dependency selection. |
| `.gitignore` | `.gitignore` update | Ignores `target` only (`.gitignore:1`). | Add Python caches/venv/build outputs without removing Rust ignore until migration cleanup. | `git status --short` should not show generated caches. | Low | With packaging setup. |
| `src/main.rs` | `main.py` or `snake_game/__main__.py` | Entry point, window settings, event loop, input/draw/update orchestration (`src/main.rs:16-51`). | Preserve 20x20 board, 500x500 window, title, ESC exit, vsync-ish behavior where available, event order. | Manual launch; integration test around main loop if framework supports headless mode. | High | After model/state modules have tests. |
| `src/game.rs` | `snake_game/game.py` | Core game state, input handling, drawing order, timing, food, collision, restart (`src/game.rs:8-167`). | Preserve strict timer thresholds, key-press movement, food lifecycle, border/self collision, restart values. | Unit tests for movement tick, eating, food respawn, game over, restart. | High | After `snake.py`, before GUI loop integration. |
| `src/snake.rs` | `snake_game/snake.py` | Direction enum, body segments, linked-list movement/growth/overlap (`src/snake.rs:12-152`). | Preserve body front=head order, last-removed-tail growth, tail-exclusion overlap. | Pure unit tests for direction, initial body, move, next-head, overlap, growth. | High | First app-code port; pure logic easiest to test. |
| `src/drawing.rs` | `snake_game/drawing.py` or renderer module | Grid-to-pixel conversion and rectangle draw helpers (`src/drawing.rs:7-31`). | Preserve 25px block size, coordinate math, border dimensions, RGBA conversion. | Coordinate assertions; optional screenshot/pixel diff. | Medium | After choosing Python renderer; before manual visual parity. |
| `README.md` | `README.md` | Run instructions (`cargo run`), controls/rules, screenshot, TODO (`README.md:7-27`). | Update run/install to Python; keep gameplay rules semantically identical. | Docs review; run documented command. | Low | Near end of first PR. |
| `LICENSE.md` | `LICENSE.md` | MIT license. | Preserve license unless project owner says otherwise. | File exists unchanged. | Low | No migration blocker. |
| `screenshot.png` | `screenshot.png` or `docs/visual-reference.png` | Visual baseline referenced by README (`README.md:5`). | Use as parity reference; not necessarily regenerated in literal pass. | Manual visual comparison. | Low | Keep through migration. |
| `target/` | none | Cargo build output, ignored by `.gitignore`. | Do not migrate generated build artifacts. | Not tracked. | Low | Ignore. |
| `.atomic/settings.json`, `.atomic/todos/*` | none/product docs only | Agent/workflow local metadata. | Not product code; do not port to Python app. | Not included in app package. | Low | Ignore for implementation. |
| `research/` | `research/` | Migration discovery docs. | Keep as handoff artifact; not runtime code. | Path exists and is cited by PR plan. | Low | Maintained throughout migration. |

## Literal translation constraints for first pass

Must preserve exactly unless user approves a behavior change:

1. Board dimensions: `20 x 20` logical cells (`src/main.rs:17`).
2. Cell size: `25.0` pixels; window size is `500 x 500` (`src/drawing.rs:7-15`).
3. Window title: `Rust Snake` (`src/main.rs:20`).
4. Background color: `[0.204, 0.286, 0.369, 1.0]` (`src/main.rs:14`).
5. Snake/food/border/game-over colors: `src/snake.rs:10`, `src/game.rs:8-10`.
6. Initial snake body: head `(4,2)`, body `(3,2)`, tail `(2,2)`, direction `Right` (`src/snake.rs:41-60`).
7. Initial food and restart food: `(5,3)` (`src/game.rs:39-41`, `src/game.rs:162-164`).
8. Arrow keys only; non-arrow keys ignored by game logic (`src/game.rs:53-60`).
9. ESC exits the window through window settings (`src/main.rs:20-21`).
10. Ignore input while game-over (`src/game.rs:48-51`).
11. Reject immediate reverse direction (`src/game.rs:62-64`).
12. A valid key press immediately moves the snake once (`src/game.rs:66-67`).
13. Automatic movement only when `waiting_time > 0.2`, not `>=` (`src/game.rs:106-108`).
14. Restart only when game-over `waiting_time > 1.0`, not `>=` (`src/game.rs:93-99`).
15. Reset `waiting_time` after any movement attempt, including collision/game-over (`src/game.rs:149-156`).
16. Missing food is regenerated during a later update, before auto movement (`src/game.rs:101-108`).
17. Food spawns inside borders with lower inclusive / upper exclusive ranges matching Rust `1..(width - 1)` (`src/game.rs:136-140`).
18. Collision/food overlap checks exclude the current tail (`src/game.rs:123-130`, `src/snake.rs:137-150`).
19. Border cells are death cells; valid snake head positions are `1 <= x <= width-2`, `1 <= y <= height-2` (`src/game.rs:128-129`).
20. Draw order: snake, food, borders, game-over overlay (`src/game.rs:70-87`).

## Later idiomatic cleanup / safe dedup candidates

Defer until after literal parity:

- Normalize `draw_rectange` spelling and improve naming.
- Split pure game state from rendering surfaces for better headless tests.
- Inject RNG or food-position generator for deterministic tests.
- Replace Rust panic assumptions with explicit Python exceptions/guards, after parity tests assert current reachable paths.
- Convert module constants to configurable settings if packaging requires it.
- Add type hints, `dataclasses`, `Enum`, and lint/format tools (`ruff`, `mypy`) once stack is stable.
- Improve game-over screen (existing README TODO), but not in first translation PR.
- Add CI/headless rendering tests if the project wants automated PR gates.

## Focused validation plan for implementation agents

Baseline/current commands:

- `cargo build` — passed; warning: no Rust edition set, defaults to 2015.
- `cargo test` — passed; `running 0 tests`.
- `cargo fmt --check` — failed on existing formatting diffs in `src/main.rs`, `src/snake.rs`, `src/drawing.rs`; this is style-only existing state and should not block behavior migration unless a Rust cleanup PR is planned.
- `cargo clippy -- -D warnings` — failed on existing style warnings (`redundant_field_names`, `single_match`, `needless_return`); useful as cleanup context, not parity baseline.

Recommended Python validation once code exists:

- Pure unit tests:
  - `Direction.opposite` mappings.
  - Initial snake body/head/tail/direction.
  - `next_head_position` for all directions without mutation.
  - `move_forward` push-head/pop-tail ordering and `last_removed_block` behavior.
  - `restore_last_removed` growth after eating.
  - `is_overlap_except_tail` excludes only the tail.
  - Reverse-direction key press is ignored.
  - Non-arrow key ignored.
  - Input ignored during game-over.
  - Movement tick only fires when elapsed time is strictly greater than `0.2`.
  - Restart only fires when game-over elapsed time is strictly greater than `1.0`.
  - Border/self collision sets game-over and resets timer.
  - Eating food marks food absent and grows snake.
  - Food respawn stays in inner board and off snake body.
- Rendering/geometry tests:
  - `to_gui_coord(20) == 500.0`; block rect `(x*25, y*25, 25, 25)`.
  - Border rectangles match top/bottom/left/right dimensions from `src/game.rs:79-82`.
  - RGBA color conversion is exact enough for selected renderer.
- Runtime/manual checks:
  - `python -m <package>` or documented command opens a `500x500` window titled `Rust Snake`.
  - Arrow keys move the green snake; orange food grows it; border/self collision shows overlay and auto-restarts after about one second.
  - ESC exits.
  - Compare layout visually with `screenshot.png`.
- Hygiene checks after stack selection:
  - `python -m pytest`
  - formatter/linter command chosen by project (`ruff format --check`, `ruff check`, etc.)
  - optional headless mode using SDL dummy video if `pygame` is chosen.

## Suggested migration sequence

1. Decide Python game/windowing library and package layout. Document choice in the first PR or an ADR-like note in `research/`.
2. Add Python project skeleton and dependency metadata without removing Rust files yet.
3. Port `src/snake.rs` to pure Python model and add unit tests.
4. Port `src/game.rs` state machine with test fixtures for timing, food, collisions, and restart.
5. Port `src/drawing.rs` geometry/rendering adapter against the chosen library.
6. Port `src/main.rs` event loop and integrate input/draw/update.
7. Perform manual GUI parity checks against README behavior and `screenshot.png`.
8. Update README run instructions and `.gitignore`.
9. After parity, remove or archive Rust files if the migration charter requires full replacement; otherwise keep temporarily for reference until Python parity is accepted.
10. Only then perform idiomatic cleanup/refactoring.

## Investigation partitions for downstream specialists

The repository is small; the following are independent enough for parallel assignment (well under 25):

1. Python target-stack decision (`pygame` vs `pyglet` vs `arcade`) and packaging implications.
2. Pure snake model translation and tests.
3. Game state/timing/collision translation and tests.
4. Rendering geometry and color parity.
5. Event-loop/input parity and manual runtime checklist.
6. RNG/food-placement determinism and test fixtures.
7. Docs/build/README/.gitignore migration.
8. CI/headless validation feasibility.
9. Visual parity/screenshot comparison workflow.
10. Cleanup/deletion plan for Rust artifacts after parity.

## Known unknowns / risks

- Python game library is unspecified; library choice affects event ordering, timing, headless tests, and packaging.
- No existing behavior tests exist; implementation agents should create tests from this inventory before or during the port.
- GUI runtime was not launched during this discovery, so interactive behavior is source-inspected plus build-validated, not manually observed in this environment.
- Timing behavior depends on Piston event cadence; Python frameworks may produce different delta/update schedules.
- Colors use Piston normalized floats; target libraries may require integer conversion and alpha handling may differ.
- `cargo fmt --check` and `cargo clippy -- -D warnings` fail on existing style issues; do not confuse these with migration regressions.
- The screenshot may not be a perfect oracle for every current frame but is the only in-repo visual fixture.
- If the desired target is terminal/curses instead of GUI, that would violate current runtime behavior unless explicitly approved.

## Partition 7/16: Food placement and RNG

### Source files / symbols

- `src/game.rs`
  - `Game::new()` seeds initial food at `(5, 3)`.
  - `Game::update()` respawns food when `food_exist == false`.
  - `Game::add_food()` currently uses `rand::thread_rng()` with retry-until-free placement.
- `src/snake.rs`
  - `Snake::is_overlap_except_tail(x, y)` defines occupied-cell avoidance and intentionally excludes the tail.
- `Cargo.toml`
  - `rand = "0.8"` is the only RNG dependency to replace.
- `README.md`
  - Confirms orange food, growth on eat, and border/self death.

### Literal behavior to preserve

1. Initial food is always `(5, 3)` on new game and restart.
2. Food is spawned only inside the inner board, matching Rust `gen_range(1..width-1)` / `gen_range(1..height-1)` semantics.
3. Spawn retries until a non-overlapping cell is found.
4. Occupancy check must match `is_overlap_except_tail` exactly, including tail exclusion.
5. Food respawn happens during `update()` after food is marked absent, not synchronously inside `check_eating()`.

### Python translation notes

- Use a deterministic Python `random.Random` strategy for tests, ideally via dependency injection or a seedable food generator.
- Default runtime can still be nondeterministic if desired, but tests should pin the RNG or stub coordinate sequence.
- Preserve the same retry loop and bounds math to avoid off-by-one bugs.
- Keep initial food fixture and restart fixture identical until parity is proven.

### Validation targets

- Unit tests for:
  - initial food fixture
  - food respawn after eating
  - food never on snake body
  - food never on border
  - deterministic sequence under a seeded RNG or stubbed generator
  - tail-exclusion semantics for occupied-cell checks
- Visual/manual check:
  - orange food renders in a free interior cell
  - eating causes growth and next food spawn

### Risks / unknowns

- Python RNG API choice may differ from Rust `gen_range` exclusivity; this is the main off-by-one risk.
- The test harness for deterministic food placement is not yet specified.
- If `Snake` storage order changes, occupancy and respawn logic will silently diverge.
