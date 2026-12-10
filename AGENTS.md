# Project Context & Agent Guidelines — `streamlit-interactive-gantt`

This repository contains **`streamlit-interactive-gantt`**, an open-source interactive drag-and-drop Gantt Chart component for **Streamlit** with native **pandas** compatibility.

- **PyPI package name**: `streamlit-interactive-gantt` (published, MIT License)
- **Python import name**: `streamlit_gantt` (`from streamlit_gantt import st_gantt`)
- **Repository**: `https://github.com/EnzoAmbrosio/streamlit-interactive-gantt`
- **Current version**: `0.2.0` (`requires-python = ">=3.10"`)

---

## Architecture

### Python package (`streamlit_gantt/`)
- `streamlit_gantt/__init__.py` — Public API exports (`st_gantt`, `GanttResult`, `GanttChange`, helpers).
- `streamlit_gantt/component.py` — `st_gantt(...)` and Streamlit Component v1 `declare_component`.
  - Uses `STREAMLIT_GANTT_DEV=1` to switch between bundled `frontend/dist/` (default) and `http://localhost:3001` (Vite dev server).
  - Uses `input_signature` + per-key `_OBSOLETE_EVENTS_KEY` in `st.session_state` to prevent stale event overwrites — works seamlessly for both stateless 5-line apps and stateful `st.session_state` + Discard + `st.data_editor` apps.
- `streamlit_gantt/data.py` — DataFrame/dict normalization, column validation with clear `ValueError` messages, and dtype/index-preserving round-trip (`prepare_gantt_input`, `apply_task_updates_to_dataframe`).
- `streamlit_gantt/models.py` — `GanttResult` (`.df`, `.tasks`, `.changed`, `.last_change`, `.event_id`, `.to_json()`, `.to_csv()`), `GanttChange`, and `pt-BR`/`en-US` UI label defaults (`resolve_labels`).
- `streamlit_gantt/py.typed` — PEP 561 typing marker.

### Frontend (`streamlit_gantt/frontend/`)
- Stack: **React 19 + TypeScript + Vite** (`vite.config.ts` sets `base: "./"` so relative asset paths resolve inside Streamlit's component prefix).
- `src/streamlit.ts` — Lightweight zero-dependency Streamlit Component v1 `postMessage` bridge (intentionally avoids `streamlit-component-lib` / Arrow JS).
- `src/dateUtils.ts` — Pure UTC-safe `YYYY-MM-DD` date arithmetic (inclusive start/end dates).
- `src/GanttChart.tsx` & `src/GanttChart.css` — Unified scroll container with sticky left sidebar (`--gantt-sidebar-width`), sticky month labels, Pointer Events for drag move & left/right edge resize, live drag tooltip, Day/Week/Month zoom, Today indicator, and automatic Streamlit light/dark theme adaptation.
- `src/App.tsx` — Syncs `localTasks` only when `args.input_signature` changes (preserving user drags in stateless Streamlit apps).
- **Important**: Compiled production assets in `streamlit_gantt/frontend/dist/` are committed to Git and packaged into the wheel. Whenever `src/` is edited, rebuild with `npm run build` before committing or packaging.

### Examples, Tests & CI/CD
- `main.py` — Minimal stateless `pandas` example.
- `app.py` — Full demo app (`st.data_editor`, optional field toggles, JSON/CSV import/export, local save to `data/tasks.json`).
- `tests/test_pandas_compat.py` — Unit tests covering pandas round-trip, dtypes, optional columns, validation, stale events, and JSON/CSV helpers.
- `.github/workflows/ci.yml` — Builds frontend, runs `pytest`, builds distributions with `uv build`, and verifies wheel contents (`frontend/dist/index.html`, `py.typed`, no `node_modules`).
- `.github/workflows/publish.yml` — Publishes to PyPI via **Trusted Publishing (OIDC)** when a GitHub Release is published.

---

## Core Design Principles & Conventions

1. **Tooling**: Always use **`uv`** for Python (`uv sync --group dev`, `uv run pytest`, `uv run streamlit run ...`, `uv build`) and **`npm`** inside `streamlit_gantt/frontend/` when touching the frontend.
2. **Pandas-first & minimal required schema**:
   - Only `name_col`, `start_col`, and `end_col` are required.
   - Optional columns (`id_col`, `group_col`, `progress_col`, `color_col`) default to `None` and must stay strictly opt-in (never forcibly inject empty columns).
   - `result.df` must preserve original column names, extra columns, original DataFrame index, and original date dtypes (`datetime64`, `datetime64[tz]`, `datetime.date`, `str`).
3. **Configurability over feature bloat**: Prefer clean, well-typed configuration options over adding unrequested complex features.
4. **Bilingual README**:
   - `README.md` is in **English** (primary, rendered on GitHub & PyPI; uses absolute GitHub URLs for repo links so they do not break on PyPI).
   - `README.pt-BR.md` is in **Portuguese (BR)**.
   - Keep both files in sync when the public API or usage changes.
5. **Privacy**: This is a public repository — never commit personal emails, private names, local filesystem paths, tokens, or `data/`.

---

## Common Commands

```bash
# Setup & tests
uv sync --group dev
uv run pytest -v

# Run examples
uv run streamlit run main.py
uv run streamlit run app.py

# Rebuild frontend bundle
cd streamlit_gantt/frontend && npm ci && npm run build

# Build & validate Python package
uv build
uvx twine check dist/*
```
