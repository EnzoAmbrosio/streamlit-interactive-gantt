from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from .data import apply_task_updates_to_dataframe, prepare_gantt_input
from .models import GanttChange, GanttResult, ViewMode, resolve_labels

_RELEASE = os.environ.get("STREAMLIT_GANTT_DEV", "").lower() not in ("1", "true", "yes")

if _RELEASE:
    _BUILD_DIR = Path(__file__).resolve().parent / "frontend" / "dist"
    _component_func = components.declare_component("streamlit_gantt", path=str(_BUILD_DIR))
else:
    _component_func = components.declare_component(
        "streamlit_gantt", url="http://localhost:3001"
    )

_OBSOLETE_EVENTS_KEY = "_streamlit_gantt_obsolete_events"


def _get_obsolete_events(component_key: str) -> set[str]:
    """Safely fetches per-key obsolete event IDs when running inside Streamlit."""
    try:
        store = st.session_state.setdefault(_OBSOLETE_EVENTS_KEY, {})
        events = store.setdefault(component_key, set())
        return events
    except Exception:
        return set()


def st_gantt(
    data: pd.DataFrame | Sequence[Mapping[str, Any]],
    *,
    name_col: str = "name",
    start_col: str = "start",
    end_col: str = "end",
    id_col: str | None = None,
    group_col: str | None = None,
    progress_col: str | None = None,
    color_col: str | None = None,
    draggable: bool = True,
    view_mode: ViewMode = "day",
    show_progress: bool | None = None,
    show_today: bool = True,
    show_toolbar: bool = True,
    show_dates_in_sidebar: bool = True,
    sidebar_width: int = 250,
    row_height: int = 46,
    height: int | None = None,
    color_palette: Sequence[str] | None = None,
    color_map: Mapping[str, str] | None = None,
    locale: str = "pt-BR",
    labels: Mapping[str, str] | None = None,
    key: str | None = None,
) -> GanttResult:
    """Renders an interactive Gantt Chart component in Streamlit.

    Fully compatible with ``pandas.DataFrame``: accepts arbitrary column names,
    preserves extra columns, original DataFrame index, and original date dtypes
    (``datetime64[ns]``, ``datetime.date``, ISO ``str``, timezone-aware timestamps)
    in ``result.df``.

    Only ``name_col``, ``start_col``, and ``end_col`` are required. All other
    columns (``id_col``, ``group_col``, ``progress_col``, ``color_col``) are
    strictly optional and disabled when ``None``.

    Parameters
    ----------
    data : pd.DataFrame or Sequence[Mapping[str, Any]]
        Input task table or list of dicts.
    name_col : str, default "name"
        Column containing the task display name.
    start_col : str, default "start"
        Column containing the task start date (inclusive).
    end_col : str, default "end"
        Column containing the task end date (inclusive).
    id_col : str or None, default None
        Optional column with unique task IDs. When ``None``, row position is used
        internally and the original DataFrame index is preserved automatically.
    group_col : str or None, default None
        Optional column used to display a group badge and share group colors.
        Leave ``None`` to omit groups entirely.
    progress_col : str or None, default None
        Optional column with numeric progress (0–100). Leave ``None`` to omit.
    color_col : str or None, default None
        Optional column with CSS/hex bar colors (e.g. ``"#3b82f6"``).
    draggable : bool, default True
        Enables drag-and-drop moving and left/right edge resizing of task bars.
    view_mode : {"day", "week", "month"}, default "day"
        Initial zoom level for the timeline.
    show_progress : bool or None, default None
        Whether to render progress shading inside task bars. Defaults to ``True``
        when ``progress_col`` is provided, and ``False`` otherwise.
    show_today : bool, default True
        Displays a vertical indicator line for today and a "Today" jump button.
    show_toolbar : bool, default True
        Displays the top toolbar with mode badge and zoom controls.
    show_dates_in_sidebar : bool, default True
        Displays formatted start/end dates and duration under each task name.
    sidebar_width : int, default 250
        Width of the left task column in pixels (clamped to >= 140).
    row_height : int, default 46
        Row height in pixels (clamped to >= 28).
    height : int or None, default None
        Optional fixed iframe height in pixels. When ``None``, auto-sizes to fit.
    color_palette : Sequence[str] or None, default None
        Custom sequence of hex colors used when ``color_col`` is not set.
    color_map : Mapping[str, str] or None, default None
        Optional mapping of ``group_name -> hex_color`` (used with ``group_col``).
    locale : str, default "pt-BR"
        Locale for date/month formatting and default UI labels (e.g. ``"pt-BR"``, ``"en-US"``).
    labels : Mapping[str, str] or None, default None
        Optional overrides for UI labels (``task_header``, ``period_header``,
        ``today``, ``day``, ``week``, ``month``, ``editable_badge``,
        ``readonly_badge``, ``empty_state``, etc.).
    key : str or None, default None
        Unique Streamlit widget key.

    Returns
    -------
    GanttResult
        Dataclass containing:
        - ``df``: updated ``pd.DataFrame`` with original schema, index, and dtypes
        - ``tasks``: updated normalized task list
        - ``changed``: ``True`` if user edits are active on top of input data
        - ``last_change``: ``GanttChange`` describing the latest drag/resize
        - ``event_id``: unique string identifier for the latest interaction
    """
    if view_mode not in ("day", "week", "month"):
        raise ValueError(
            f"view_mode inválido: {view_mode!r}. Use 'day', 'week' ou 'month'."
        )

    prepared = prepare_gantt_input(
        data,
        name_col=name_col,
        start_col=start_col,
        end_col=end_col,
        id_col=id_col,
        group_col=group_col,
        progress_col=progress_col,
        color_col=color_col,
        color_map=color_map,
    )

    effective_show_progress = (
        show_progress if show_progress is not None else (progress_col is not None)
    )
    resolved_labels = resolve_labels(locale=locale, overrides=labels)
    safe_row_height = max(28, int(row_height))
    safe_sidebar_width = max(140, int(sidebar_width))
    palette_list = list(color_palette) if color_palette else None

    raw_result = _component_func(
        tasks=prepared.tasks,
        input_signature=prepared.input_signature,
        draggable=bool(draggable),
        view_mode=view_mode,
        show_progress=bool(effective_show_progress),
        show_today=bool(show_today),
        show_toolbar=bool(show_toolbar),
        show_dates_in_sidebar=bool(show_dates_in_sidebar),
        sidebar_width=safe_sidebar_width,
        locale=locale,
        row_height=safe_row_height,
        height=height,
        color_palette=palette_list,
        labels=resolved_labels,
        key=key,
        default=None,
    )

    state_key = key or "__default__"
    obsolete_events = _get_obsolete_events(state_key)

    if isinstance(raw_result, Mapping):
        event_id = str(raw_result.get("event_id", ""))
        result_sig = str(raw_result.get("input_signature", ""))

        if result_sig and result_sig != prepared.input_signature:
            # Input data changed externally since this drag event -> mark stale & ignore
            if event_id:
                obsolete_events.add(event_id)
        elif event_id and event_id not in obsolete_events:
            updated_tasks = list(raw_result.get("tasks", prepared.tasks))
            updated_df = apply_task_updates_to_dataframe(prepared, updated_tasks)
            raw_change = raw_result.get("last_change")
            change_obj = (
                GanttChange.from_payload(raw_change)
                if isinstance(raw_change, Mapping)
                else None
            )
            return GanttResult(
                df=updated_df,
                tasks=updated_tasks,
                changed=True,
                last_change=change_obj,
                event_id=event_id,
            )

    return GanttResult(
        df=prepared.source_df.copy(),
        tasks=[dict(t) for t in prepared.tasks],
        changed=False,
        last_change=None,
        event_id=None,
    )
