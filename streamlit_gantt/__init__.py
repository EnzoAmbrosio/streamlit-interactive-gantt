from __future__ import annotations

import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal, Sequence

import pandas as pd
import streamlit.components.v1 as components

_RELEASE = os.environ.get("STREAMLIT_GANTT_DEV", "").lower() not in ("1", "true", "yes")

if _RELEASE:
    _BUILD_DIR = Path(__file__).resolve().parent / "frontend" / "dist"
    _component_func = components.declare_component("streamlit_gantt", path=str(_BUILD_DIR))
else:
    _component_func = components.declare_component(
        "streamlit_gantt", url="http://localhost:3001"
    )

ViewMode = Literal["day", "week", "month"]


def _to_iso_date(value: Any, fallback: str) -> str:
    """Normalizes date/datetime/Timestamp/string values to YYYY-MM-DD."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return fallback
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return fallback
        return value.strftime("%Y-%m-%d")
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text:
        return fallback
    try:
        parsed = pd.to_datetime(text)
        if pd.isna(parsed):
            return fallback
        return parsed.strftime("%Y-%m-%d")
    except Exception:
        return fallback


def normalize_tasks(
    data: pd.DataFrame | Sequence[dict[str, Any]],
    *,
    id_col: str = "id",
    name_col: str = "name",
    start_col: str = "start",
    end_col: str = "end",
    progress_col: str | None = "progress",
    color_col: str | None = "color",
    group_col: str | None = "group",
) -> list[dict[str, Any]]:
    """Converts a DataFrame or list of dicts into the canonical Gantt task format."""
    if isinstance(data, pd.DataFrame):
        records = data.to_dict(orient="records")
    else:
        records = list(data)

    today_str = date.today().isoformat()
    normalized: list[dict[str, Any]] = []

    for idx, row in enumerate(records):
        raw_id = row.get(id_col)
        task_id = str(raw_id).strip() if raw_id is not None and not pd.isna(raw_id) else f"task-{idx + 1}"
        if not task_id:
            task_id = f"task-{idx + 1}"

        raw_name = row.get(name_col)
        name = str(raw_name).strip() if raw_name is not None and not pd.isna(raw_name) else f"Tarefa {idx + 1}"
        if not name:
            name = f"Tarefa {idx + 1}"

        start_str = _to_iso_date(row.get(start_col), today_str)
        end_str = _to_iso_date(row.get(end_col), start_str)
        if end_str < start_str:
            end_str = start_str

        task: dict[str, Any] = {
            "id": task_id,
            "name": name,
            "start": start_str,
            "end": end_str,
        }

        if progress_col and progress_col in row:
            raw_prog = row.get(progress_col)
            if raw_prog is not None and not pd.isna(raw_prog):
                try:
                    task["progress"] = int(max(0, min(100, round(float(raw_prog)))))
                except (ValueError, TypeError):
                    task["progress"] = 0
            else:
                task["progress"] = 0

        if color_col and color_col in row:
            raw_color = row.get(color_col)
            if raw_color is not None and not pd.isna(raw_color) and str(raw_color).strip():
                task["color"] = str(raw_color).strip()

        if group_col and group_col in row:
            raw_group = row.get(group_col)
            if raw_group is not None and not pd.isna(raw_group) and str(raw_group).strip():
                task["group"] = str(raw_group).strip()

        normalized.append(task)

    return normalized


def tasks_to_dataframe(tasks: Sequence[dict[str, Any]]) -> pd.DataFrame:
    """Converts normalized Gantt tasks into a pandas DataFrame with proper date types."""
    if not tasks:
        return pd.DataFrame(columns=["id", "name", "group", "start", "end", "progress", "color"])

    df = pd.DataFrame(tasks)
    for col, default in [
        ("id", ""),
        ("name", ""),
        ("group", ""),
        ("start", date.today().isoformat()),
        ("end", date.today().isoformat()),
        ("progress", 0),
        ("color", ""),
    ]:
        if col not in df.columns:
            df[col] = default

    df["start"] = pd.to_datetime(df["start"]).dt.date
    df["end"] = pd.to_datetime(df["end"]).dt.date
    df["progress"] = pd.to_numeric(df["progress"], errors="coerce").fillna(0).astype(int)
    df["group"] = df["group"].fillna("").astype(str)
    df["color"] = df["color"].fillna("").astype(str)
    return df[["id", "name", "group", "start", "end", "progress", "color"]]


def save_tasks_json(tasks: Sequence[dict[str, Any]], filepath: str | Path) -> Path:
    """Persists Gantt tasks to a JSON file on disk."""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = normalize_tasks(tasks)
    path.write_text(json.dumps(normalized, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_tasks_json(filepath: str | Path) -> list[dict[str, Any]]:
    """Loads Gantt tasks from a JSON file on disk."""
    path = Path(filepath)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("O arquivo JSON deve conter uma lista de tarefas.")
    return normalize_tasks(raw)


def st_gantt(
    data: pd.DataFrame | Sequence[dict[str, Any]],
    *,
    draggable: bool = True,
    view_mode: ViewMode = "day",
    show_progress: bool = True,
    show_today: bool = True,
    locale: str = "pt-BR",
    row_height: int = 46,
    height: int | None = None,
    id_col: str = "id",
    name_col: str = "name",
    start_col: str = "start",
    end_col: str = "end",
    progress_col: str | None = "progress",
    color_col: str | None = "color",
    group_col: str | None = "group",
    key: str | None = None,
) -> dict[str, Any] | None:
    """Renders an interactive Gantt Chart component in Streamlit.

    Parameters
    ----------
    data : DataFrame or list of dicts
        Task records with at least name, start, and end dates.
    draggable : bool, default True
        Enables drag-and-drop moving and left/right edge resizing of task bars.
    view_mode : {"day", "week", "month"}, default "day"
        Initial zoom level for the timeline.
    show_progress : bool, default True
        Displays progress fill inside task bars.
    show_today : bool, default True
        Displays a vertical indicator line for today's date.
    locale : str, default "pt-BR"
        Locale used for date/month formatting.
    row_height : int, default 46
        Row height in pixels.
    height : int or None, default None
        Optional fixed iframe height in pixels. If None, auto-sizes to content.
    key : str or None, default None
        Unique Streamlit widget key.

    Returns
    -------
    dict or None
        When the user drags or resizes a task, returns a dict with keys:
        - ``tasks``: updated list of normalized task dicts
        - ``last_change``: dict describing the latest drag/resize event
        - ``event_id``: unique string identifier for the interaction event
    """
    tasks = normalize_tasks(
        data,
        id_col=id_col,
        name_col=name_col,
        start_col=start_col,
        end_col=end_col,
        progress_col=progress_col,
        color_col=color_col,
        group_col=group_col,
    )

    result = _component_func(
        tasks=tasks,
        draggable=draggable,
        view_mode=view_mode,
        show_progress=show_progress,
        show_today=show_today,
        locale=locale,
        row_height=row_height,
        height=height,
        key=key,
        default=None,
    )
    return result


__all__ = [
    "st_gantt",
    "normalize_tasks",
    "tasks_to_dataframe",
    "save_tasks_json",
    "load_tasks_json",
]
