# Rust Snake Python Migration Iteration 4 Technical Design Document / RFC

| Document Metadata      | Details                                             |
| ---------------------- | --------------------------------------------------- |
| Author(s)              | Norin Lavaee                                        |
| Status                 | Draft (RFC)                                         |
| Team / Owner           | rust-snake-atomic maintainers / migration owner TBD |
| Created / Last Updated | 2026-06-03 / 2026-06-03                            |

## 1. Executive Summary

This RFC updates the literal Rust-to-Python migration plan for iteration 4/4. The invariant charter remains: migrate the game from Rust to Python, and open all PRs against this fork, `rust-snake-atomic` (`origin https://github.com/flora131/rust-snake-atomic.git`), not upstream.

The repository already contains a traceable Python/pygame port:

- `src/main.rs` → `snake_game/__main__.py`
- `src/game.rs` → `snake_game/game.py`
- `src/snake.rs` → `snake_game/snake.py`
- `src/drawing.rs` → `snake_game/drawing.py`
- Python packaging in `pyproject.toml`
- Parity tests in `tests/test_game.py`, `tests/test_snake.py`, and `tests/test_drawing.py`

Latest review artifact `/tmp/atomic-ralph-run-szU5RJ/review-round-3.json` has one unresolved finding: `snake_game/__main__.py:17-18` requests `vsync=1` but still uses pygame’s default `flags=0`. Pygame 2.6.1 documentation states the `vsync` request only works at all with `pygame.OPENGL` or `pygame.SCALED`. Iteration 4 should therefore keep the literal pygame port but create the display with a vsync-capable flag, preferably `pygame.SCALED`, because it preserves the existing 2D `pygame.Surface` drawing path used by `snake_game/drawing.py`.

## 2. Context and Motivation

### 2.1 Current State

The source project is a small single-process desktop Snake game, not a service. The primary research artifact, `research/2026-06-04-you-are-performing-senior-engineering-discovery-for-a-large-codebase-migration-b.md`, and canonical inventory `research/migration_inventory.md` confirm there are no HTTP APIs, auth, persistence, queues, background jobs, deployment manifests, or CI requirements in scope.

Current evidence:

- Rust source:
  - `src/main.rs:16-51` owns the Rust entrypoint and event loop.
  - `src/main.rs:20-24` creates the `Rust Snake` window and calls `window_settings.set_vsync(true)`.
  - `src/game.rs:15-167` owns state, input, timing, collision, food, drawing order, and restart.
  - `src/snake.rs:12-152` owns direction, body order, movement, growth, and tail-excluding overlap.
  - `src/drawing.rs:7-31` owns `BLOCK_SIZE = 25.0` and rectangle geometry.
- Python port:
  - `pyproject.toml:5-24` requires Python `>=3.10`, pins `pygame==2.6.1`, includes `pytest==8.4.2`, and exposes script `rust-snake`.
  - `snake_game/__main__.py:13-48` is the Python/pygame entrypoint.
  - `snake_game/__main__.py:17-19` currently calls `pygame.display.set_mode(size, vsync=1)` without `pygame.SCALED` or `pygame.OPENGL`.
  - `snake_game/game.py:25-144`, `snake_game/snake.py:15-112`, and `snake_game/drawing.py:9-59` are literal translations.
  - `README.md:9-29` documents Python install/run commands and retains Rust as a migration reference.
- Tests:
  - `tests/test_game.py:21-153` covers game state, input, timing, collision, eating, food respawn, and tail behavior.
  - `tests/test_snake.py:8-60` covers direction, body order, movement, growth, and overlap.
  - `tests/test_drawing.py:12-63` covers coordinate conversion, color conversion, geometry, and draw order.
- Pygame docs:
  - `.venv/lib/python3.13/site-packages/pygame/docs/generated/_sources/ref/display.rst.txt:175-178` says `vsync=1` only works at all when `set_mode()` uses `pygame.OPENGL` or `pygame.SCALED`.

Current validation during this RFC investigation:

- `.venv/bin/python -m pytest -q` passed: `22 passed in 0.10s`.
- `cargo test` passed with Cargo’s existing warning that no Rust edition is set; Rust still has `0 tests`.
- Headless pygame draw smoke passed under `SDL_VIDEODRIVER=dummy`.
- Headless pygame `set_mode(..., pygame.SCALED, vsync=1)` smoke passed with dummy-driver warning `no fast renderer available`.
- `cargo fmt --check` and `cargo clippy -- -D warnings` still fail on pre-existing Rust formatting/style issues.
- `.gitignore:2` now excludes `research/.deep-research-*/`; current hygiene checks show `0` untracked deep-research, `.atomic`, egg-info, pycache, and pytest-cache candidates.

### 2.2 The Problem

Iteration 3 added `vsync=1`, but the latest review correctly finds this is insufficient. With default pygame display flags, the Python port does not effectively preserve Rust’s explicit `WindowSettings::set_vsync(true)` contract.

The unresolved review finding is:

- `[P2] Use a vsync-capable display mode`
- Location: `snake_game/__main__.py:17-18`
- Required design response: pair `vsync=1` with `pygame.OPENGL` or `pygame.SCALED`.

Because the current drawing implementation uses normal pygame `Surface` operations (`pygame.draw.rect`, alpha overlays, and `pygame.display.flip()` in `snake_game/drawing.py:41-59` and `snake_game/__main__.py:37-42`), `pygame.SCALED` is the least disruptive vsync-capable mode. `pygame.OPENGL` would expand scope into renderer changes and is not appropriate for the literal pass.

## 3. Goals and Non-Goals

### 3.1 Functional Goals

1. Preserve literal Rust-to-Python traceability:
   - `src/main.rs` → `snake_game/__main__.py`
   - `src/game.rs` → `snake_game/game.py`
   - `src/snake.rs` → `snake_game/snake.py`
   - `src/drawing.rs` → `snake_game/drawing.py`
2. Address latest review round 3 by making pygame display creation vsync-capable:
   - use `pygame.SCALED`;
   - keep `vsync=1`;
   - preserve the existing logical 500×500 surface.
3. Preserve gameplay behavior:
   - 20×20 board, 25px cells, logical 500×500 surface
   - title `Rust Snake`
   - ESC exits
   - arrow-key-only movement
   - valid key press immediately moves once
   - reverse direction rejected
   - strict `waiting_time > 0.2` auto-move
   - strict `waiting_time > 1.0` restart
   - initial/restart food `(5,3)`
   - initial snake head `(4,2)` with body `(3,2)`, `(2,2)`
   - tail-excluding collision checks
   - draw order: snake → food → borders → game-over overlay
4. Keep runtime entrypoints working:
   - `python -m snake_game`
   - installed script `rust-snake`
5. Preserve PR hygiene:
   - no `.atomic/`
   - no `research/.deep-research-*`
   - no caches, virtualenvs, egg-info, or generated build outputs.
6. Rerun focused validation and record results.
7. Prepare PR handoff against `origin/master` / `origin/HEAD` in the fork.

### 3.2 Non-Goals (Out of Scope)

1. No gameplay changes or new features.
2. No broad idiomatic Python refactor, MVC rewrite, deduplication, dependency swap, or architectural cleanup.
3. No OpenGL renderer rewrite in this literal pass.
4. No removal of Rust source, `Cargo.toml`, or `Cargo.lock` in this iteration.
5. No upstream PRs.
6. No deployment work.
7. No server, API, auth, database, persistence, telemetry, or background job behavior.
8. No CI expansion unless separately approved.
9. No destructive git cleanup.
10. No committing local Atomic state, raw research scratch directories, caches, virtualenvs, egg-info, or generated artifacts.
11. No visual redesign beyond preserving the current rectangles, colors, borders, overlay, and screenshot-level behavior.

## 4. Proposed Solution (High-Level Design)

Keep the existing Python/pygame literal architecture. Iteration 4 is a narrow review-remediation pass:

1. Update `snake_game/__main__.py` display creation from “vsync keyword only” to “vsync-capable display mode”:

   ```python
   DISPLAY_FLAGS = pygame.SCALED

   window = pygame.display.set_mode(
       (to_gui_coord_u32(width), to_gui_coord_u32(height)),
       DISPLAY_FLAGS,
       vsync=1,
   )
   ```

2. Do not change:
   - event ordering;
   - `clock.tick(60) / 1000.0`;
   - input handling;
   - game state;
   - snake movement;
   - drawing helpers;
   - tests unrelated to the display-mode review finding.

3. Validate that `pygame.SCALED + vsync=1` is accepted in the pinned pygame environment, while documenting that real vsync remains hardware/driver dependent per pygame docs.

### 4.1 System Architecture Diagram

```mermaid
flowchart TD
    User["User<br/>Arrow keys + ESC"] --> Main["pygame runtime loop<br/>snake_game/__main__.py"]
    Main --> Display["pygame.display.set_mode<br/>size=500x500 logical<br/>flags=pygame.SCALED<br/>vsync=1"]
    RustMain["Rust parity reference<br/>src/main.rs<br/>WindowSettings::set_vsync(true)"] -. parity contract .-> Display
    PygameDocs["pygame 2.6.1 docs<br/>vsync requires OPENGL or SCALED"] -. design constraint .-> Display

    Main -->|KEYDOWN arrows| Input["Game.key_pressed()<br/>snake_game/game.py"]
    Main -->|draw frame| Draw["Game.draw()<br/>snake_game/game.py"]
    Main -->|delta seconds| Update["Game.update(delta_time)<br/>snake_game/game.py"]

    Input --> State["In-memory game state<br/>snake, food, timers, game-over"]
    Update --> State
    State --> Snake["Snake model<br/>snake_game/snake.py<br/>Direction, Block, body"]
    State --> RNG["Python random.Random<br/>randrange(1, width - 1)"]

    Draw --> Drawing["Drawing helpers<br/>snake_game/drawing.py<br/>BLOCK_SIZE = 25.0"]
    Snake --> Drawing
    Drawing --> Display

    Tests["pytest parity tests<br/>tests/test_game.py<br/>tests/test_snake.py<br/>tests/test_drawing.py"] --> State
    Tests --> Snake
    Tests --> Drawing

    Hygiene["PR hygiene gates<br/>.gitignore<br/>no scratch/local artifacts"] --> PR["PR against fork<br/>origin/HEAD -> origin/master<br/>flora131/rust-snake-atomic"]
    Display --> PR
```

### 4.2 Architectural Pattern

The architecture remains a literal, imperative, single-process desktop game loop:

- `snake_game/__main__.py` owns process startup, pygame display creation, event polling, draw, update, and shutdown.
- `snake_game/game.py` owns mutable game state and game rules.
- `snake_game/snake.py` owns snake body and movement semantics.
- `snake_game/drawing.py` owns grid-to-pixel geometry and rectangle drawing.
- `tests/` owns parity coverage because Rust has no meaningful tests.
- `research/` contains durable migration handoff artifacts; raw `.deep-research-*` scratch runs are excluded.

The only architectural adjustment is selecting `pygame.SCALED` as the display flag required to make the existing `vsync=1` request meaningful.

### 4.3 Key Components

| Component | Responsibility | Technology Stack | Justification |
| --------- | -------------- | ---------------- | ------------- |
| `snake_game/__main__.py` | Runtime entrypoint, pygame display, input/draw/update loop, vsync-capable display request | Python + pygame | Literal target for `src/main.rs`; latest review requires `pygame.SCALED` or `pygame.OPENGL` with `vsync=1`. |
| `snake_game/game.py` | Game aggregate, timing, input, collision, food, restart, draw orchestration | Python + pygame key constants | Literal target for `src/game.rs`; highest behavior-risk module. |
| `snake_game/snake.py` | Direction enum, block model, head-first body, movement, growth, overlap | Python `Enum`, `dataclass`, list | Literal target for `src/snake.rs`; pure logic covered by tests. |
| `snake_game/drawing.py` | Coordinate conversion, color conversion, block/rectangle drawing | Python + pygame `Surface`/`Rect` | Literal target for `src/drawing.rs`; makes `pygame.SCALED` preferable to `pygame.OPENGL`. |
| `pyproject.toml` | Python packaging, dependency pins, console script | setuptools, pygame, pytest | Replaces Cargo runtime path for Python while keeping setup minimal. |
| `tests/` | Behavior parity validation | pytest | Verifies Rust behavior that the source project does not test. |
| `README.md` | User install/run docs and gameplay rules | Markdown | Documents Python run path while retaining Rust reference during migration. |
| `.gitignore` | Exclude generated and scratch artifacts | Git ignore rules | Keeps `research/.deep-research-*`, caches, virtualenvs, egg-info, and `target/` out of PRs. |
| `research/research_doc_path.md` + `research/migration_inventory.md` | Durable migration handoff | Markdown | Keeps large research handoff path-based and reviewer-friendly. |
| Rust `src/` + Cargo files | Parity reference retained during pass 1 | Rust, Piston, rand | Required until Python parity is accepted; not removed in iteration 4. |

## 5. Detailed Design

### 5.1 API Interfaces

There are no HTTP APIs, RPC APIs, auth contracts, database interfaces, or external service integrations.

Runtime interfaces:

| Interface | Evidence | Contract |
| --------- | -------- | -------- |
| `python -m snake_game` | `README.md:17-21`, `snake_game/__main__.py:13-48` | Launch the pygame game window. |
| `rust-snake` | `pyproject.toml:20-21`, `README.md:23-27` | Installed console script pointing to `snake_game.__main__:main`. |
| `cargo run` | `README.md:29` | Retained Rust reference during migration, not the primary target runtime. |

Core module interfaces:

| Interface | Evidence | Contract |
| --------- | -------- | -------- |
| `main()` | `snake_game/__main__.py:13-48` | Initialize pygame, create display, set caption, handle quit/ESC, route keydown events, draw, update, quit pygame. |
| `Game(width, height, rng=None)` | `snake_game/game.py:25-43` | Initialize snake, fixed food `(5,3)`, board dimensions, timer, game-over state, and optional RNG seam. |
| `Game.key_pressed(key)` | `snake_game/game.py:45-65` | Ignore game-over/non-arrow/reverse input; valid arrows immediately move. |
| `Game.update(delta_time)` | `snake_game/game.py:84-99` | Accumulate time, restart after strict threshold, respawn food, auto-move after strict threshold. |
| `Game.draw(surface)` | `snake_game/game.py:67-82` | Draw snake, food, borders, overlay in Rust order. |
| `Direction`, `Block`, `Snake` | `snake_game/snake.py:15-112` | Preserve direction mapping, body order, movement, growth, and tail exclusion. |
| Drawing helpers | `snake_game/drawing.py:13-59` | Preserve 25px grid conversion, colors, rectangles, and alpha overlay handling. |

Iteration-4 display interface requirement:

```python
DISPLAY_FLAGS = pygame.SCALED

pygame.display.set_mode(
    (to_gui_coord_u32(width), to_gui_coord_u32(height)),
    DISPLAY_FLAGS,
    vsync=1,
)
```

The contract is to request a vsync-capable pygame display mode. Actual vertical synchronization remains backend/hardware dependent.

### 5.2 Data Model / Schema

There is no persisted schema and no data migration.

In-memory models:

| Model | Fields / Constants | Evidence |
| ----- | ------------------ | -------- |
| Board | `width = 20`, `height = 20` | `src/main.rs:17`, `snake_game/__main__.py:14` |
| Display | logical 500×500 surface, `pygame.SCALED`, `vsync=1` | `src/main.rs:20-24`, `snake_game/__main__.py:17-19`, pygame docs lines `175-178` |
| Geometry | `BLOCK_SIZE = 25.0` | `src/drawing.rs:7`, `snake_game/drawing.py:9` |
| Game | `snake`, `food_exist`, `food_x`, `food_y`, `width`, `height`, `is_game_over`, `waiting_time`, `rng` | `src/game.rs:15-31`, `snake_game/game.py:25-43` |
| Snake | `moving_direction`, head-first `body`, `last_removed_block` | `src/snake.rs:34-38`, `snake_game/snake.py:37-45` |
| Colors | Rust normalized RGBA converted to pygame channels | `src/game.rs:8-10`, `src/snake.rs:10`, `snake_game/drawing.py:21-25` |
| Durable research handoff | `research/research_doc_path.md`, `research/migration_inventory.md`, primary research summary | `research/research_doc_path.md:5` |
| Raw scratch artifacts | `research/.deep-research-*` | Excluded by `.gitignore:2`; not part of product data model |

### 5.3 Algorithms and State Management

Behavior-critical algorithms remain unchanged except for the display-mode flag.

1. Window creation and frame pacing:
   - Rust creates a window titled `Rust Snake` and calls `set_vsync(true)` before building the window (`src/main.rs:20-24`).
   - Python must create the same logical 500×500 surface and request `pygame.SCALED` with `vsync=1`.
   - Keep `clock.tick(60) / 1000.0` unless a later parity review approves changing frame pacing.

2. Event sequencing:
   - Rust handles key press, then draw, then update (`src/main.rs:35-49`).
   - Python should keep event polling, draw, flip, tick, update in `snake_game/__main__.py:27-42`.

3. Input:
   - Game-over input is ignored.
   - Only arrow keys map to directions.
   - Reverse direction is rejected.
   - A valid arrow key immediately calls `update_snake`.

4. Timing:
   - `waiting_time` accumulates each update.
   - Restart uses strict `> 1.0`.
   - Auto-move uses strict `> 0.2`.
   - `tests/test_game.py:72-100` covers both strict thresholds.

5. Collision and food:
   - Next head is checked before mutation.
   - Self-collision uses tail-excluding overlap.
   - Border cells are invalid.
   - Food respawn uses `randrange(1, width - 1)` and retries while overlapping.
   - `tests/test_game.py:103-153` covers collision, eating, respawn, and tail-cell behavior.

6. Drawing:
   - Draw order remains snake → food → top border → bottom border → left border → right border → overlay.
   - `tests/test_drawing.py:28-63` verifies draw order and border geometry.
   - Use `pygame.SCALED` rather than `pygame.OPENGL` so `pygame.draw.rect` and alpha overlay behavior remain in the current surface path.

7. PR hygiene:
   - Scratch research directories must stay ignored or removed before staging.
   - Local Atomic state must remain excluded.
   - Generated artifacts such as `__pycache__/`, `.pytest_cache/`, `.venv/`, `*.egg-info/`, and `target/` must remain out of the PR.

## 6. Alternatives Considered

| Option | Pros | Cons | Reason for Rejection |
| ------ | ---- | ---- | -------------------- |
| Leave current `set_mode(size, vsync=1)` with default `flags=0` | Smallest code diff; current tests pass. | Latest review shows this does not satisfy pygame’s vsync semantics; docs require `OPENGL` or `SCALED`. | Rejected for iteration 4. |
| Use `pygame.SCALED` with `vsync=1` | Minimal change; satisfies pygame vsync-capable-mode requirement; preserves normal `Surface` drawing path; dummy smoke passes. | Actual vsync still backend-dependent; `SCALED` can affect physical window scaling on some displays. | Selected, not rejected. |
| Use `pygame.OPENGL` with `vsync=1` | Also satisfies pygame’s documented vsync-capable flags. | Existing drawing uses `pygame.draw.rect` and alpha surfaces; OpenGL mode would require renderer rewrite and broader testing. | Rejected for literal pass. |
| Rely only on `clock.tick(60)` for frame pacing | Simple and already present. | Not equivalent to Rust’s explicit `set_vsync(true)` request and does not address review finding. | Rejected. |
| Switch from pygame to pyglet/arcade for stronger vsync control | Could provide a more explicit vsync API. | Reopens settled stack decision, rewrites existing port/tests, and violates pass-1 constraints. | Rejected. |
| Remove Rust source in the same iteration | Makes the repo look fully migrated. | Removes parity reference before acceptance and expands scope. | Rejected until Python parity is accepted. |
| Commit raw `research/.deep-research-*` scratch artifacts | Preserves every generated note. | Bloats PR and violates path-based handoff constraints. | Rejected; `.gitignore:2` excludes these artifacts. |

## 7. Cross-Cutting Concerns

### 7.1 Security and Privacy

The game remains a local desktop process with no network calls, accounts, auth, telemetry, persistence, or secrets.

Requirements:

- Do not add network behavior.
- Do not add telemetry.
- Keep dependencies explicit in `pyproject.toml`.
- Do not commit `.atomic/`, virtualenvs, caches, egg-info, or raw deep-research scratch transcripts.
- Open PRs only against `flora131/rust-snake-atomic`.

### 7.2 Observability Strategy

Runtime observability is not applicable for this local game. Migration observability is reproducible validation evidence:

- `pytest` output for Python parity tests.
- `cargo test` output for retained Rust baseline.
- Headless pygame draw smoke output.
- Headless pygame `pygame.SCALED + vsync=1` smoke output.
- Git hygiene command output showing no raw scratch/local artifacts in the PR candidate.
- Manual GUI smoke checklist before PR if a display is available.

### 7.3 Scalability and Capacity Planning

No capacity planning is required:

- Fixed 20×20 board.
- In-memory state only.
- O(n) snake overlap checks intentionally match Rust behavior.
- No server, database, queue, or multi-user load exists.
- `pygame.SCALED` affects local presentation only and does not introduce capacity concerns.

## 8. Migration, Rollout, and Testing

### 8.1 Deployment Strategy

There is no deployment target. Rollout is a PR against the fork repository. Current remote evidence shows:

- `origin https://github.com/flora131/rust-snake-atomic.git`
- `origin/HEAD -> origin/master`
- no `origin/main` branch available in this checkout.

Iteration-4 rollout plan:

1. Update `snake_game/__main__.py` to pass `pygame.SCALED` and `vsync=1` to `pygame.display.set_mode(...)`.
2. Keep all game logic and drawing helpers unchanged unless a focused test seam is needed.
3. Preserve `.gitignore:2` for `research/.deep-research-*/`.
4. Stage only intended PR files:
   - `.gitignore`
   - `README.md`
   - `pyproject.toml`
   - `snake_game/`
   - `tests/`
   - canonical `research/` docs
   - `specs/`
5. Do not stage local investigation artifacts unless explicitly approved.
6. Confirm no staged or untracked raw scratch/local artifacts remain.
7. Rerun focused validation.
8. Prepare PR handoff against `origin/master` / `origin/HEAD`.

### 8.2 Data Migration Plan

No data migration is required.

All game state is in memory. Existing artifacts retained during this pass:

- Rust source and Cargo files as parity reference.
- `LICENSE.md`.
- `screenshot.png`.
- Canonical migration research docs.

Generated build outputs, local harness state, and raw scratch research runs are not migrated.

### 8.3 Test Plan

Validation evidence from this RFC investigation:

| Command | Result | Notes |
| ------- | ------ | ----- |
| `.venv/bin/python -m pytest -q` | Pass | `22 passed in 0.10s`. |
| `cargo test` | Pass | Rust builds and runs `0 tests`; warning: no Rust edition set, defaults to 2015. |
| `SDL_VIDEODRIVER=dummy .venv/bin/python - <<'PY' ... Game(20, 20).draw(surface) ... PY` | Pass | Printed `dummy draw smoke passed`. |
| `SDL_VIDEODRIVER=dummy .venv/bin/python - <<'PY' ... pygame.display.set_mode((25, 25), vsync=1) ... PY` | Pass but insufficient | Confirms keyword acceptance only; latest review requires a vsync-capable flag. |
| `SDL_VIDEODRIVER=dummy .venv/bin/python - <<'PY' ... pygame.display.set_mode((25, 25), pygame.SCALED, vsync=1) ... PY` | Pass with warning | Printed `dummy set_mode SCALED+vsync accepted`; dummy driver warned `no fast renderer available`. |
| `cargo fmt --check` | Fail | Existing formatting diffs in `src/drawing.rs`, `src/main.rs`, and `src/snake.rs`; do not fix in this literal pass unless separately approved. |
| `cargo clippy -- -D warnings` | Fail | Existing Rust style warnings as errors: redundant field names, single-pattern `match`, needless `return`. |
| `git ls-files --others --exclude-standard \| grep -c '^research/\.deep-research-'` | Pass | Current count `0`; `.gitignore:2` excludes scratch runs. |
| `git ls-files --others --exclude-standard \| grep -c '^\.atomic/'` | Pass | Current count `0`; `.git/info/exclude` also contains `.atomic/`. |
| `git ls-files --others --exclude-standard \| grep -c '^rust_snake_atomic\.egg-info/'` | Pass | Current count `0`; `.gitignore:19` excludes egg-info. |
| `git diff --check origin/master -- . ':!research/.deep-research-*'` | Pass | No whitespace errors reported. |
| Manual interactive GUI smoke | Skipped | RFC stage ran headless; must be performed before PR if display is available. |

Required before PR:

1. Re-run `.venv/bin/python -m pytest -q`.
2. Re-run `cargo test`.
3. Re-run headless pygame draw smoke.
4. Re-run headless pygame `pygame.SCALED + vsync=1` smoke.
5. Verify source contains the vsync-capable display request:
   - `rg -n 'set_mode|SCALED|vsync' snake_game/__main__.py`
6. Verify raw scratch artifacts are not PR candidates:
   - `git ls-files --others --exclude-standard | grep '^research/\.deep-research-'` should produce no output.
   - `git diff --name-only --cached | grep '^research/\.deep-research-'` should produce no output.
7. Verify local harness/generated state is not a PR candidate:
   - `git ls-files --others --exclude-standard | grep '^\.atomic/'` should produce no output.
   - `git diff --name-only --cached | grep '^\.atomic/'` should produce no output.
   - repeat for `__pycache__/`, `.pytest_cache/`, `.venv/`, `*.egg-info/`, and `target/` if staging changes.
8. Perform manual GUI smoke when a display is available:
   - launch `python -m snake_game`;
   - verify logical 500×500 game surface titled `Rust Snake`;
   - verify arrow movement, ESC exit, food, growth, border/self collision, overlay, and restart;
   - compare visually with `screenshot.png`;
   - note whether `pygame.SCALED` changes physical window size on the tester’s platform.

## 9. Open Questions / Unresolved Issues

1. Who will implement and attest the `pygame.SCALED + vsync=1` display-mode change in `snake_game/__main__.py`? `[OWNER: migration owner]`
2. Is `pygame.SCALED` acceptable if some platforms scale the physical window while preserving the 500×500 logical surface? `[OWNER: repo maintainer]`
3. If `pygame.SCALED` is rejected, should the project accept backend-dependent `flags=0` vsync limitations or approve an OpenGL renderer rewrite? `[OWNER: repo maintainer]`
4. Who will run the manual GUI smoke before PR handoff? `[OWNER: QA/reviewer]`
5. Should CI be added for `pytest` after this literal pass, or deferred to a later cleanup iteration? `[OWNER: repo maintainer]`
6. When should Rust source/Cargo artifacts be removed after Python parity is accepted? `[OWNER: repo maintainer]`
7. Should a future cleanup rename `draw_rectange` to `draw_rectangle`, or should the typo remain for traceability? `[OWNER: migration owner]`
8. Does the project require a Python lockfile after the literal migration PR, or is pinned `pyproject.toml` metadata sufficient for now? `[OWNER: repo maintainer]`
