# streamlit-interactive-gantt

[![PyPI version](https://img.shields.io/pypi/v/streamlit-interactive-gantt.svg)](https://pypi.org/project/streamlit-interactive-gantt/)
[![Python versions](https://img.shields.io/pypi/pyversions/streamlit-interactive-gantt.svg)](https://pypi.org/project/streamlit-interactive-gantt/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/EnzoAmbrosio/streamlit-interactive-gantt/blob/main/LICENSE)

**English** | [Português (Brasil)](https://github.com/EnzoAmbrosio/streamlit-interactive-gantt/blob/main/README.pt-BR.md)

An interactive **Gantt Chart** custom component for **Streamlit** featuring **drag-and-drop** task scheduling (move bars and resize start/end dates from edges) with native **pandas** compatibility.

## Key features

- **Interactive Drag & Drop** (toggleable via `draggable=True/False`):
  - Drag a bar body to shift start and end dates while preserving duration.
  - Drag the left or right edge handle to resize task duration.
  - Live tooltip showing updated dates and duration while dragging.
- **Full `pandas` compatibility**:
  - Only 3 columns are required (`name`, `start`, `end` — or any custom column names you specify).
  - Optional columns (`id`, `group`, `progress`, `color`) are disabled by default (`None`).
  - `result.df` preserves **original column names**, **extra columns**, **original index**, and **original date dtypes** (`datetime64`, `datetime64[tz]`, `datetime.date`, or `str`).
- **Configurable & lightweight**:
  - **Day**, **Week**, and **Month** zoom scales, **Today** indicator line, optional toolbar, configurable sidebar width, custom color palettes/maps, built-in `en-US` / `pt-BR` labels, and automatic Streamlit light/dark theme adaptation.
  - Pre-built React/TypeScript frontend bundled in the wheel (no Node.js required at runtime).

## Installation

```bash
pip install streamlit-interactive-gantt
```

Or with [`uv`](https://docs.astral.sh/uv/):

```bash
uv add streamlit-interactive-gantt
```

## Quick start (minimal example)

```python
import pandas as pd
import streamlit as st
from streamlit_gantt import st_gantt

df = pd.DataFrame({
    "task": ["Planning", "Development", "Testing", "Deploy"],
    "start": pd.to_datetime(["2026-12-08", "2026-12-11", "2026-12-17", "2026-12-21"]),
    "end": pd.to_datetime(["2026-12-10", "2026-12-16", "2026-12-20", "2026-12-22"]),
    "owner": ["Alice", "Bob", "Carol", "Dave"],  # extra columns are preserved
})

result = st_gantt(df, name_col="task", start_col="start", end_col="end", locale="en-US")

st.dataframe(result.df)

st.download_button(
    "Download CSV",
    data=result.to_csv(index=False),
    file_name="schedule.csv",
    mime="text/csv",
)
```

## Return value (`GanttResult`)

`st_gantt(...)` always returns a `GanttResult` dataclass:

| Attribute / Method | Description |
| --- | --- |
| `df` | Updated `pd.DataFrame` preserving original schema, extra columns, index, and date dtypes. |
| `tasks` | Normalized list of task dictionaries. |
| `changed` | `True` when drag/resize edits are active relative to the input data. |
| `last_change` | `GanttChange` with `task_id`, `task_name`, `action`, `old_start`, `old_end`, `new_start`, `new_end`. |
| `event_id` | Unique identifier for the latest user interaction event. |
| `to_json(path=None)` | Returns JSON string or writes directly to `path` if provided. |
| `to_csv(path=None, index=False)` | Returns CSV string or writes directly to `path` if provided. |

## Full configuration

```python
result = st_gantt(
    df,
    # Required columns
    name_col="task",
    start_col="start",
    end_col="end",
    # Optional columns (None disables them)
    id_col=None,
    group_col="team",
    progress_col="progress",
    color_col=None,
    color_map={"Backend": "#10b981", "Design": "#8b5cf6"},
    # Behavior & appearance
    draggable=True,
    view_mode="day",              # "day" | "week" | "month"
    show_progress=None,           # defaults to True when progress_col is set
    show_today=True,
    show_toolbar=True,
    show_dates_in_sidebar=True,
    sidebar_width=250,
    row_height=46,
    height=None,
    color_palette=None,
    locale="en-US",               # "en-US" | "pt-BR"
    labels={"task_header": "Deliverable"},
    key="my_gantt",
)
```

## Running the repository examples

```bash
uv sync
uv run streamlit run main.py   # minimal example
uv run streamlit run app.py    # full demo with editable table, import, and persistence
```

## Testing & development

See [CONTRIBUTING.md](https://github.com/EnzoAmbrosio/streamlit-interactive-gantt/blob/main/CONTRIBUTING.md) for instructions on running tests, developing the frontend, and building the package.

## License

Distributed under the MIT License. See [LICENSE](https://github.com/EnzoAmbrosio/streamlit-interactive-gantt/blob/main/LICENSE) for details.
