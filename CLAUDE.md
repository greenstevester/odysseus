# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Odysseus is a self-hosted AI workspace (chat, agents, deep research, documents, email, calendar, memory/skills) — a FastAPI backend serving a vanilla-JS front-end. Python 3.11+. License is AGPL-3.0-or-later.

## Branch model

- **`dev`** is the default branch and where all PRs land. **`main`** is the curated stable branch, fast-forwarded from `dev` at releases. Open PRs against `dev`.
- Commits use Conventional Commits: `type(scope): summary` (e.g. `fix(search): ...`, `feat(notes): ...`).

## Commands

### Run the app

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python setup.py                       # first-run setup (creates admin account)
python -m uvicorn app:app --host 127.0.0.1 --port 7000
```

Docker path: `docker compose up -d --build`, logs via `docker compose logs --tail=120 odysseus`. macOS native: `./start-macos.sh` (port 7860). `requirements-optional.txt` unlocks extras (PDF rendering, local STT, etc.) and is not installed by default.

### Tests

```bash
python -m pytest                                  # full suite
python -m pytest tests/test_agent_loop.py        # single file
python -m pytest tests/test_agent_loop.py -k name # single test
```

Every test is auto-tagged at collection with `area_*` and `sub_*` markers derived from its filename (`tests/_taxonomy.py`). Areas: `security`, `routes`, `services`, `cli`, `js`, `helpers`, `unit`, `uncategorized`. Use `tests/run_focus.py` for focused slices:

```bash
python3 tests/run_focus.py --area security
python3 tests/run_focus.py --area services --sub-area cookbook
python3 tests/run_focus.py --fast                 # fast lane: excludes `slow`-marked tests
python3 tests/run_focus.py --area services -- --maxfail=1 -q
```

Test policy lives in `tests/TESTING_STANDARD.md` and `tests/README.md`. Key rules: only mark a test `slow` with duration evidence (`--durations`); don't weaken tests with `skip`/`xfail` to pass CI; avoid expanding the root `tests/conftest.py`; shared helpers live in `tests/helpers/` and are documented in `tests/README.md` — don't stretch one beyond its intended use.

### Syntax checks (what CI runs)

```bash
python -m compileall -q app.py core routes src services scripts tests
node --check static/js/<file-you-changed>.js      # skip vendored static/lib
```

There is no linter/formatter config and no JS build step — `static/` is served as-is.

## Architecture

### Backend flow

`app.py` is a slim orchestrator: it sets up middleware (CORS, gzip, security headers), calls `src/app_initializer.initialize_managers()` to build the manager objects, then wires ~40 routers. Routers are created by `setup_*_routes(...)` factory functions in `routes/` that take their manager dependencies explicitly (manual DI) — when adding an endpoint, find the feature's route module and its factory rather than touching `app.py` middleware sections.

- **`core/`** — infrastructure: `auth.py` (AuthManager, per-user privileges, admin gating), `database.py` (SQLAlchemy; SQLite at `data/app.db` by default), `middleware.py`, `session_manager.py`, `atomic_io.py`. `core/constants.py` only re-exports `src/constants.py` for backward compatibility.
- **`src/`** — business logic. Key pieces:
  - `llm_core.py` — streaming client for OpenAI-compatible endpoints (vLLM, llama.cpp, Ollama, OpenRouter, OpenAI, Copilot); provider detection and fallback.
  - `endpoint_resolver.py` — the single place that resolves/normalizes backend endpoint URLs. Don't re-implement endpoint logic.
  - `agent_loop.py` — streaming multi-round agent loop on top of `stream_llm()`; the LLM invokes tools by writing fenced code blocks. Tool machinery is split across `tool_schemas.py` / `tool_parsing.py` / `tool_execution.py` / `tool_implementations.py` / `tool_policy.py` / `tool_security.py`, plus `src/agent_tools/` (filesystem, subprocess, web).
  - `chat_processor.py` / `chat_handler.py` — chat pipeline (URL extraction, web search enrichment, untrusted-context wrapping via `prompt_security.py`).
  - `memory.py` / `memory_vector.py` / `chroma_client.py` — persistent memory on ChromaDB + fastembed.
  - `mcp_manager.py` — MCP client management; built-in servers live in `mcp_servers/`.
  - `task_scheduler.py`, `bg_jobs.py`, `event_bus.py` — background work and cron-style tasks.
- **`routes/`** — one module per feature (chat, session, email, calendar, cookbook, gallery, …) exposing a `setup_*_routes` factory; shared logic in `*_helpers.py` siblings.
- **`services/`** — heavier subsystems as packages: `hwfit/` (Cookbook hardware-fit/model serving), `research/`, `search/`, `memory/`, `docs/`, `tts/`, `stt/`, `shell/`.
- **`scripts/`** — `odysseus-*` CLI entry points (mail, memory, tasks, …) and ops scripts (GPU checks, migrations).

### Front-end

`static/` is a no-build vanilla-JS PWA: `index.html` + `app.js` + ~80 ES modules in `static/js/` + one large `style.css`. Vendored libs in `static/lib/` (excluded from syntax checks).

### Data

All user state lives in `data/` (gitignored): `app.db`, `settings.json`, `auth.json`, `chroma/`, uploads. The source tree must be treated as read-only at runtime (it is in Docker).

## Project conventions (enforced in review)

**Constants over literals.** Every persisted path has a named constant in `src/constants.py` (`AUTH_FILE`, `SETTINGS_FILE`, `CHROMA_DIR`, …) — import it; never build paths from `Path(__file__)`, `/app/...`, or relative `"data/..."` strings. For internal/loopback URLs use `internal_api_base()` from `src.constants`, not `http://localhost:7000`. If a value has no constant and is used more than once, add one to `src/constants.py` (the single source of truth; `core/constants.py` is a re-export shim).

**Visual style is load-bearing.** For any change affecting the UI (HTML/CSS/SVG/DOM-drawing JS):
- Reuse existing CSS variables (`--red`, `--fg`, `--bg`, `--card`, `--border`, …); no new color values, font sizes, or spacing units.
- Reuse existing button/input/card/border classes; extend existing widgets instead of adding parallel components.
- **No Unicode emoji in UI or code** — use inline SVG matching the monochrome icon style in `static/index.html`, or plain text.
- Monospaced `Fira Code` is the primary UI font; dark theme is the default and light-mode work goes through the existing theme system.
- Run the app and verify visually; PRs for UI changes need a screenshot (mobile too if affected).

**Scope discipline.** One bug fix or feature per PR; no broad rewrites, formatting-only changes, or file moves mixed with logic changes.
