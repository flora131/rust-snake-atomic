# Rust Snake Python Migration Cleanup Technical Design Document / RFC

| Document Metadata      | Details                                             |
| ---------------------- | --------------------------------------------------- |
| Author(s)              | Norin Lavaee                                        |
| Status                 | Draft (RFC)                                        |
| Team / Owner           | rust-snake-atomic maintainers / migration owner TBD |
| Created / Last Updated | 2026-06-03 / 2026-06-03                            |

## 1. Executive Summary

This RFC plans iteration 1/4 for the idiomatic target-stack cleanup pass after the literal Rust-to-Python migration of the Snake game. The invariant charter remains: migrate the game from Rust to Python, and open PRs against this fork, `flora131/rust-snake-atomic`, not the upstream repository.

The repository currently contains a Python/pygame literal port in `snake_game/`, packaging in `pyproject.toml`, parity tests in `tests/`, and retained Rust parity sources in `src/`. The cleanup pass should keep behavior unchanged while making the Python implementation safer and more idiomatic where reviewable:

- preserve pygame runtime behavior, including `pygame.SCALED` + `vsync=1` in `snake_game/__main__.py`;
- decouple domain game logic from raw pygame key constants where safe;
- correct internal naming issues such as `draw_rectange` / `rectange_rect`;
- improve domain error handling around snake growth;
- tighten tests around display configuration, input mapping, and renamed helpers;
- keep generated/stale context artifacts out of the PR;
- validate with Python tests, compile checks, retained Rust baseline tests, headless pygame smokes, and PR hygiene checks.

This pass must not add gameplay features, remove Rust sources, switch GUI libraries, rewrite rendering, introduce persistence/services, or perform destructive git cleanup.

## 2. Context and Motivation

### 2.1 Current State

The codebase is a small local desktop Snake game, not a service. The primary research artifact `research/2026-06-04-you-are-performing-senior-engineering-discovery-for-a-large-codebase-migration-b.md` and `research/migration_inventory.md` report no routing, API, auth, sessions, persistence, jobs, DBs, deployment stack, or CI requirements.

Current implementation evidence:

- Python package:
  - `snake_game/__main__.py:14` defines `main()`.
  - `snake_game/__main__.py:18-22` creates the pygame display.
  - `snake_game/__main__.py:11` sets `DISPLAY_FLAGS = pygame.SCALED`.
  - `snake_game/__main__.py:23` sets the window title to `Rust Snake`.
  - `snake_game/__main__.py:44-45` computes `delta_time` and calls `game.update(delta_time)`.
  - `snake_game/game.py:25-144` owns game state, input, timing, collision, food, restart, and draw orchestration.
  - `snake_game/snake.py:15-112` owns `Direction`, `Block`, `Snake`, movement, growth, and tail-excluding overlap.
  - `snake_game/drawing.py:9-59` owns `BLOCK_SIZE`, coordinate conversion, color conversion, rectangles, and pygame drawing helpers.
- Packaging and docs:
  - `pyproject.toml:10-13` requires Python `>=3.10` and pins `pygame==2.6.1`.
  - `pyproject.toml:17` pins `pytest==8.4.2` for dev tests.
  - `pyproject.toml:21` exposes the `rust-snake` console script.
  - `README.md:20` documents `python -m snake_game`.
  - `README.md:26` documents `rust-snake`.
  - `README.md:29` retains `cargo run` as a Rust reference path during migration.
- Tests:
  - `tests/test_game.py:21-153` covers fixture state, key behavior, strict timers, collision, eating, food respawn, and tail-cell allowance.
  - `tests/test_snake.py:8-60` covers direction opposites, body order, movement, growth, and overlap.
  - `tests/test_drawing.py:12-63` covers geometry, color conversion, and draw order.
- Legacy parity reference:
  - `src/main.rs:20-24` creates a Piston window and enables vsync.
  - `src/game.rs:35-166` defines the original game state transitions.
  - `src/snake.rs:41-150` defines original snake movement and tail-excluding overlap.
  - `src/drawing.rs:7-31` defines the original 25px grid geometry.
- Repository state:
  - Current branch: `flora131/rust-snake/migrate-python`.
  - Remote: `https://github.com/flora131/rust-snake-atomic.git`.
  - `origin/HEAD` points to `origin/master`; `origin/main` is not present.
  - Untracked generated/context directories include `context-build/`, `rfc-iteration-1/`, and `rfc-iteration-3/`.

Validation during RFC investigation:

- `.venv/bin/python -m pytest -q` passed: `22 passed`.
- `.venv/bin/python -m compileall -q snake_game tests` passed.
- `cargo test` passed with `0 tests` and the existing Rust no-edition warning.
- No configured Python lint/type tooling was found in `pyproject.toml`; only `[tool.setuptools]` is present.
- Prior implementation notes report `cargo fmt --check` and `cargo clippy -- -D warnings` fail on pre-existing retained-Rust formatting/style issues.

The latest literal-pass review artifact `/tmp/atomic-ralph-run-szU5RJ/review-round-4.json` found no code behavior issue after the `pygame.SCALED` fix, but both reviewers flagged stale untracked `context-build/iteration4-current-state.md` because it contradicts current code. This cleanup pass must explicitly avoid staging stale generated context artifacts or must regenerate/remove them only with approval.

### 2.2 The Problem

The literal Python port intentionally mirrors Rust structure and naming. That preserved traceability, but it leaves non-idiomatic Python surfaces that make future maintenance harder:

- `snake_game/game.py` imports pygame and compares raw pygame key constants inside domain logic.
- `snake_game/drawing.py` preserves the Rust typo `draw_rectange` / `rectange_rect`.
- `snake_game/snake.py:97-100` raises a generic `RuntimeError` for missing removed-tail state.
- Tests duplicate helper logic such as `body_positions()` in `tests/test_game.py:7-8` and `tests/test_snake.py:4-5`.
- There is no focused test that asserts the entrypoint requests `pygame.SCALED` with `vsync=1`.
- Stale generated context directories are visible as untracked files and can confuse PR review if staged.

The cleanup pass must improve these areas without changing gameplay behavior, PR scope, or the chosen Python/pygame stack.

## 3. Goals and Non-Goals

### 3.1 Functional Goals

1. Preserve all migration parity invariants:
   - 20×20 board, 25px cells, logical 500×500 surface.
   - title `Rust Snake`.
   - `pygame.SCALED` + `vsync=1` display request.
   - arrow-key movement and ESC exit.
   - valid arrow key immediately moves once.
   - reverse direction rejected.
   - game-over input ignored.
   - strict `waiting_time > 0.2` auto-move.
   - strict `waiting_time > 1.0` restart.
   - initial/restart food `(5, 3)`.
   - initial snake body `[(4,2), (3,2), (2,2)]`.
   - tail-excluding collision.
   - draw order: snake → food → borders → overlay.
2. Improve Python naming where safe:
   - introduce `rectangle_rect()` and `draw_rectangle()`;
   - update Python call sites and tests;
   - optionally retain misspelled aliases for one pass to reduce compatibility risk.
3. Decouple domain logic from pygame key constants:
   - move key-to-direction mapping to the entrypoint/input adapter;
   - have `Game` accept domain `Direction` values for movement requests.
4. Improve error handling:
   - replace generic missing-tail `RuntimeError` with a domain-specific exception subclassing `RuntimeError`.
5. Improve test structure:
   - add coverage for display flags / vsync request;
   - centralize duplicated test helpers where reviewable;
   - keep all existing parity assertions.
6. Preserve dependency scope:
   - keep `pygame==2.6.1`;
   - keep `pytest==8.4.2`;
   - do not switch GUI libraries;
   - do not add lint/type dependencies unless approved.
7. Keep PR hygiene clean:
   - do not stage `.atomic/`, caches, virtualenvs, egg-info, `target/`, raw deep-research scratch, `context-build/`, or generated RFC context directories.
8. Run and record validation:
   - pytest;
   - Python compile check;
   - retained Rust `cargo test`;
   - focused headless pygame smokes;
   - git hygiene checks;
   - note pre-existing Rust fmt/clippy failures without treating them as cleanup regressions.
9. Prepare PR handoff only against the fork repository.

### 3.2 Non-Goals (Out of Scope)

1. No gameplay changes or new features.
2. No game-over screen redesign despite the README TODO.
3. No switch from pygame to pyglet, arcade, OpenGL, or another renderer.
4. No Rust source, `Cargo.toml`, or `Cargo.lock` removal in this cleanup pass.
5. No server/API/auth/database/persistence/telemetry/background-job additions.
6. No destructive git cleanup.
7. No upstream PR.
8. No broad architecture rewrite, ECS/MVC migration, or fixed-timestep redesign.
9. No CI addition unless separately approved.
10. No dependency lockfile addition unless separately approved.

## 4. Proposed Solution (High-Level Design)

The cleanup pass should retain the current single-process pygame architecture while moving Rust-literal seams into idiomatic Python boundaries.

Recommended implementation shape:

1. Keep `snake_game/__main__.py` as the runtime boundary for pygame initialization, display creation, event polling, and shutdown.
2. Move raw pygame-key translation out of `Game` and into the runtime/input boundary.
3. Keep `Game` as the in-memory aggregate for rules, timers, food, restart, and draw orchestration.
4. Keep `Snake` as the domain model for body movement, growth, and overlap.
5. Correct drawing-helper names while preserving behavior and, if desired, temporary aliases.
6. Add focused tests for the new boundaries and for `pygame.SCALED` + `vsync=1`.
7. Keep generated context artifacts out of the PR.

### 4.1 System Architecture Diagram

```mermaid
flowchart TD
    User["User<br/>Arrow keys + ESC"] --> Entry["pygame entrypoint<br/>snake_game/__main__.py"]

    Entry --> Display["pygame display<br/>500x500 logical surface<br/>flags=pygame.SCALED<br/>vsync=1"]
    Entry --> InputMap["Input adapter<br/>pygame key -> Direction"]
    Entry --> Game["Game aggregate<br/>snake_game/game.py"]

    InputMap -->|Direction| Game
    Game -->|movement / collision| Snake["Snake domain model<br/>snake_game/snake.py<br/>Direction, Block, body"]
    Game -->|food placement| RNG["random.Random / injected RNG"]
    Game -->|draw state| Drawing["Drawing helpers<br/>snake_game/drawing.py<br/>BLOCK_SIZE=25<br/>draw_rectangle"]
    Snake --> Drawing
    Drawing --> Display

    Rust["Retained Rust parity reference<br/>src/main.rs<br/>src/game.rs<br/>src/snake.rs<br/>src/drawing.rs"] -. behavior parity .-> Game
    Rust -. geometry parity .-> Drawing

    Tests["pytest parity tests<br/>tests/test_game.py<br/>tests/test_snake.py<br/>tests/test_drawing.py<br/>new entry/input tests"] --> Entry
    Tests --> InputMap
    Tests --> Game
    Tests --> Snake
    Tests --> Drawing

    Hygiene["PR hygiene<br/>.gitignore + staging checks<br/>exclude generated context"] --> PR["PR against fork<br/>flora131/rust-snake-atomic"]
```

### 4.2 Architectural Pattern

The architecture remains an imperative, local desktop game loop with a clearer boundary between framework code and domain code:

- **Framework boundary:** `snake_game/__main__.py` owns pygame display, events, clock, and shutdown.
- **Input adapter:** pygame key constants are translated to domain `Direction` values before entering game rules.
- **Domain aggregate:** `snake_game/game.py` owns mutable game state and rules.
- **Domain model:** `snake_game/snake.py` owns movement, growth, and overlap.
- **Rendering adapter:** `snake_game/drawing.py` owns pygame rectangle drawing and geometry.
- **Tests:** `tests/` remains the behavior oracle for parity because retained Rust has no meaningful tests.

This pattern preserves reviewability: each cleanup should be traceable to one boundary improvement, with tests proving behavior did not change.

### 4.3 Key Components

| Component | Responsibility | Technology Stack | Justification |
| --------- | -------------- | ---------------- | ------------- |
| `snake_game/__main__.py` | Runtime entrypoint, display setup, pygame event loop, ESC/QUIT handling, key adapter invocation | Python + pygame | Keeps framework-specific logic at the edge; current evidence at `snake_game/__main__.py:14-47`. |
| Input adapter helper/module | Translate pygame key constants to `Direction | None` | Python + pygame constants + `Direction` | Removes pygame dependency from domain rules in `Game.key_pressed()` while preserving arrow-only behavior. |
| `snake_game/game.py` | Game aggregate: timers, food, collision, restart, draw orchestration | Python domain logic + pygame surface for drawing | Highest behavior-risk module; cleanup should reduce framework coupling without changing state transitions. |
| `snake_game/snake.py` | Snake movement, body order, growth, overlap, domain errors | Python `Enum`, `dataclass`, list | Pure domain model; safe place for domain-specific missing-tail error. |
| `snake_game/drawing.py` | Coordinate conversion, color conversion, rectangle helpers, alpha overlay | Python + pygame `Rect`/`Surface` | Naming cleanup target; preserves Rust geometry from `src/drawing.rs:7-31`. |
| `tests/` | Parity and cleanup regression tests | pytest | Main safety net; current suite already has 22 parity tests. |
| `pyproject.toml` | Python package and dependency declaration | setuptools, pygame, pytest | Keep dependency scope stable unless approved. |
| `.gitignore` / staging checks | Exclude generated and local workflow artifacts | Git | Addresses review-round-4 stale context finding and prevents noisy PRs. |
| `src/` + Cargo files | Retained parity reference | Rust, Piston, rand | Not removed during this cleanup pass. |
| `research/` + `specs/` | Migration evidence and planning artifacts | Markdown | Durable handoff; raw scratch directories remain excluded. |

## 5. Detailed Design

### 5.1 API Interfaces

There are no HTTP, RPC, database, auth, or service APIs.

Runtime interfaces must remain stable:

| Interface | Current Evidence | Cleanup Contract |
| --------- | ---------------- | ---------------- |
| `python -m snake_game` | `README.md:20`, `snake_game/__main__.py:14` | Launches the pygame game. |
| `rust-snake` | `pyproject.toml:21`, `README.md:26` | Console script still calls `snake_game.__main__:main`. |
| `cargo run` | `README.md:29` | Retained as Rust parity reference only. |

Internal interface changes proposed:

| Current Interface | Proposed Interface | Notes |
| ----------------- | ------------------ | ----- |
| `Game.key_pressed(key: int)` comparing `pygame.K_*` | `Game.request_direction(direction: Direction)` or equivalent domain method | Keeps raw pygame keys outside `game.py`; behavior remains arrow-only through adapter. |
| raw key handling in `__main__.py` | `direction_from_key(key: int) -> Direction | None` | Non-arrow keys still ignored; ESC remains handled by entrypoint. |
| `rectange_rect(...)` | `rectangle_rect(...)` | Correct spelling; old alias may remain temporarily. |
| `draw_rectange(...)` | `draw_rectangle(...)` | Correct spelling; update `Game.draw()` and tests. |
| generic `RuntimeError("last_removed_block is None")` | `MissingRemovedTailError(RuntimeError)` | More explicit domain error while preserving RuntimeError compatibility. |

Behavior-critical interfaces that should not change:

- `Game.update(delta_time: float)`.
- `Game.draw(surface: pygame.Surface)`.
- `Snake.move_forward(direction: Direction | None)`.
- `Snake.next_head_position(direction: Direction | None)`.
- `Snake.is_overlap_except_tail(x: int, y: int)` unless renamed with tests and aliases.

### 5.2 Data Model / Schema

There is no persisted schema and no data migration.

In-memory models remain:

| Model | Fields / Constants | Evidence |
| ----- | ------------------ | -------- |
| Board | `width = 20`, `height = 20` | `snake_game/__main__.py:15`, `src/main.rs:17` |
| Display | 500×500 logical surface, `pygame.SCALED`, `vsync=1` | `snake_game/__main__.py:11`, `snake_game/__main__.py:18-22` |
| Geometry | `BLOCK_SIZE = 25.0` | `snake_game/drawing.py:9`, `src/drawing.rs:7` |
| Game | snake, food state, board dimensions, game-over flag, waiting timer, RNG seam | `snake_game/game.py:25-43` |
| Snake | moving direction, head-first body, last removed block | `snake_game/snake.py:37-45` |
| Direction | `UP`, `DOWN`, `LEFT`, `RIGHT` | `snake_game/snake.py:15-19` |
| Block | integer `x`, `y` fields | `snake_game/snake.py:31-34` |
| Colors | converted Rust normalized RGBA constants | `snake_game/game.py:11-13`, `snake_game/snake.py:10`, `snake_game/drawing.py:21-25` |

Allowed data-model cleanup:

- Rename internal attributes only with direct test updates and no behavior changes.
- Prefer adding aliases/properties when renaming could confuse review or break existing imports.
- Do not add persistence, save files, settings files, or external configuration.

### 5.3 Algorithms and State Management

Algorithms must remain behavior-identical.

1. **Display setup**
   - Keep `pygame.SCALED` and `vsync=1`.
   - Keep logical size derived from `to_gui_coord_u32(20) == 500`.
   - Add a test seam for display arguments without launching an infinite loop.

2. **Input flow**
   - Current: pygame key integer enters `Game.key_pressed()`.
   - Proposed: pygame key integer enters input adapter; adapter returns `Direction | None`; game receives a domain direction.
   - ESC remains a runtime concern in `__main__.py`.
   - Non-arrow keys still do nothing.

3. **Movement**
   - Valid direction input immediately calls the same movement path as before.
   - Reverse direction remains rejected.
   - `waiting_time` resets after movement attempt or collision.

4. **Timing**
   - Preserve strict comparisons:
     - auto-move only when `waiting_time > 0.2`;
     - restart only when `waiting_time > 1.0`.
   - Do not introduce a fixed timestep in this pass.

5. **Collision**
   - Check next head before mutation.
   - Self-collision uses tail-excluding overlap.
   - Border cells remain invalid.

6. **Food**
   - Initial and restart food remain `(5, 3)`.
   - Missing food respawns during update before movement.
   - RNG uses `randrange(1, width - 1)` / `randrange(1, height - 1)`.
   - Tail-cell allowance remains covered.

7. **Drawing**
   - Rename helper functions without changing geometry or alpha behavior.
   - Keep draw order exactly as tested in `tests/test_drawing.py:28-63`.

8. **Generated artifact hygiene**
   - Do not include `context-build/iteration4-current-state.md` unless regenerated to match current code.
   - Prefer excluding generated context directories from PR staging over deleting them.

## 6. Alternatives Considered

| Option | Pros | Cons | Reason for Rejection |
| ------ | ---- | ---- | -------------------- |
| Do nothing after literal translation | Maximum traceability to Rust; lowest immediate risk. | Leaves pygame coupling in domain logic, typo-preserved APIs, generic errors, and stale context artifact risk. | Rejected because pass 2 explicitly requests idiomatic target-stack cleanup. |
| Broad architecture rewrite into MVC/ECS/fixed-timestep engine | Cleaner long-term architecture; easier future feature work. | High behavior-regression risk; much harder to review; expands scope beyond migration charter. | Rejected for this cleanup pass. |
| Minimal boundary/naming/error cleanup | Improves Python maintainability while keeping behavior and tests stable. | Requires careful test updates and review discipline. | Selected. |
| Switch from pygame to pyglet/arcade | Could provide different event/rendering abstractions. | Reopens settled target-stack decision and invalidates existing tests/port. | Rejected. |
| Use pygame OpenGL renderer for vsync | Could satisfy vsync through another documented flag. | Requires renderer rewrite; conflicts with current `pygame.Surface` drawing path. | Rejected. |
| Remove Rust sources now | Makes repository look fully migrated. | Removes parity reference before acceptance; violates pass constraints. | Rejected. |
| Add full lint/type tooling immediately | Better long-term Python hygiene. | Adds dependency/tooling scope and possible noisy findings unrelated to behavior cleanup. | Deferred unless approved in open questions. |

## 7. Cross-Cutting Concerns

### 7.1 Security and Privacy

The application remains a local desktop game:

- no network calls;
- no user accounts;
- no authentication or authorization;
- no persistence;
- no telemetry;
- no secrets.

Security/privacy requirements for this pass:

- Do not introduce network behavior or telemetry.
- Keep dependency changes minimal and explicit in `pyproject.toml`.
- Do not commit `.atomic/`, virtualenvs, caches, egg-info, target output, or raw scratch research.
- Open PRs only against `flora131/rust-snake-atomic`.

### 7.2 Observability Strategy

There is no runtime observability requirement for this local game. Observability for the migration is validation evidence:

- pytest output;
- Python compile output;
- retained Rust `cargo test` output;
- headless pygame display/draw smoke output;
- `rg` evidence for display flags and renamed helpers;
- git hygiene output;
- manual GUI smoke notes when available;
- implementation notes documenting behavior parity and remaining gaps.

### 7.3 Scalability and Capacity Planning

No capacity planning is required:

- fixed 20×20 board;
- in-memory state only;
- single local player;
- O(n) snake overlap checks remain acceptable and match Rust behavior;
- no server, queue, database, or multi-user load exists.

The cleanup pass should not optimize algorithms unless behavior and reviewability remain obvious.

## 8. Migration, Rollout, and Testing

### 8.1 Deployment Strategy

There is no deployment. Rollout is a code-review PR in the fork.

Recommended rollout:

1. Start from the current literal Python translation checkout.
2. Create or update a branch in `flora131/rust-snake-atomic`.
3. If PR #1 is still open, decide whether this cleanup is:
   - a follow-up commit on the existing migration PR, or
   - a stacked cleanup PR based on the migration branch.
4. If PR #1 is merged, target the fork default branch `origin/master`.
5. Never target upstream.
6. Stage only intended source, tests, docs, and canonical spec/research artifacts.
7. Do not stage:
   - `context-build/`;
   - `rfc-iteration-*/`;
   - `.atomic/`;
   - `.venv/`;
   - `.pytest_cache/`;
   - `__pycache__/`;
   - `rust_snake_atomic.egg-info/`;
   - `target/`;
   - `research/.deep-research-*`.
8. Record behavior parity notes, validation evidence, remaining gaps, and review guidance in the PR handoff.

### 8.2 Data Migration Plan

No data migration is required.

All application state is in memory and resets per process/game restart. The cleanup pass retains:

- Rust source and Cargo files as parity reference;
- `LICENSE.md`;
- `screenshot.png`;
- canonical `research/` and `specs/` artifacts.

Generated/local artifacts are not product data and must not be migrated into the PR.

### 8.3 Test Plan

Current investigation baseline:

| Check | Result |
| ----- | ------ |
| `.venv/bin/python -m pytest -q` | Passed, `22 passed`. |
| `.venv/bin/python -m compileall -q snake_game tests` | Passed. |
| `cargo test` | Passed, `0 tests`, existing Rust no-edition warning. |
| Python lint/type config search | No configured `ruff`, `mypy`, `pyright`, or `black` found. |
| Prior `cargo fmt --check` | Fails on pre-existing retained-Rust formatting drift. |
| Prior `cargo clippy -- -D warnings` | Fails on pre-existing retained-Rust style warnings. |

Required validation for implementation:

1. Python parity:
   - `.venv/bin/python -m pytest -q`
   - `.venv/bin/python -m compileall -q snake_game tests`
2. Focused tests to add/update:
   - display setup requests `pygame.SCALED` and `vsync=1`;
   - key adapter maps only arrows to `Direction`;
   - non-arrow keys remain ignored;
   - renamed drawing helpers preserve exact geometry;
   - missing-tail error is domain-specific and still a `RuntimeError`.
3. Pygame headless smokes:
   - dummy display can create the scaled/vsync mode;
   - dummy surface draw smoke still succeeds.
4. Retained Rust baseline:
   - `cargo test`
   - do not treat existing Rust fmt/clippy failures as blockers unless Rust files are edited.
5. Hygiene:
   - `git status --short`
   - `git diff --check origin/master -- . ':!research/.deep-research-*'`
   - verify no staged/untracked PR candidates from generated/local artifacts.
6. Manual GUI smoke when a display is available:
   - launch `python -m snake_game`;
   - verify title, 500×500 logical surface, arrow controls, ESC exit, food, growth, collisions, overlay, restart;
   - compare visually with `screenshot.png`;
   - note platform-specific `pygame.SCALED` behavior.

## 9. Open Questions / Unresolved Issues

1. Should cleanup be appended to PR #1 or opened as a stacked/follow-up PR? `[OWNER: migration owner]`
2. Should misspelled drawing helpers keep temporary aliases for compatibility, or should they be fully renamed in one pass? `[OWNER: repo maintainer]`
3. Should internal `Game` attribute names such as `food_exist` be renamed now, or deferred to reduce diff noise? `[OWNER: migration owner]`
4. Should this pass add Ruff or another Python lint/type tool, or only run currently configured validation? `[OWNER: repo maintainer]`
5. Who will run and attest the manual GUI smoke on a real display? `[OWNER: QA/reviewer]`
6. Should generated directories like `context-build/` and `rfc-iteration-*/` be added to `.gitignore`, or simply left untracked and unstaged? `[OWNER: repo maintainer]`
7. When should retained Rust sources and Cargo files be removed after Python parity is accepted? `[OWNER: repo maintainer]`
8. Is a Python lockfile required after migration, or are pinned `pyproject.toml` dependencies sufficient for this repository? `[OWNER: repo maintainer]`
