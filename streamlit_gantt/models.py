from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Mapping

import pandas as pd

ViewMode = Literal["day", "week", "month"]
ChangeAction = Literal["move", "resize-start", "resize-end"]

DEFAULT_LABELS_PT: dict[str, str] = {
    "task_header": "Tarefa",
    "period_header": "Período",
    "today": "Hoje",
    "day": "Dia",
    "week": "Semana",
    "month": "Mês",
    "editable_badge": "Drag & Drop ativo — arraste os blocos ou as bordas",
    "readonly_badge": "Modo somente leitura",
    "empty_state": "Nenhuma tarefa configurada.",
    "resize_start_title": "Arraste para alterar a data de início",
    "resize_end_title": "Arraste para alterar a data de término",
    "duration_suffix": "d",
}

DEFAULT_LABELS_EN: dict[str, str] = {
    "task_header": "Task",
    "period_header": "Period",
    "today": "Today",
    "day": "Day",
    "week": "Week",
    "month": "Month",
    "editable_badge": "Drag & Drop enabled — drag bars or edges",
    "readonly_badge": "Read-only mode",
    "empty_state": "No tasks to display.",
    "resize_start_title": "Drag to change start date",
    "resize_end_title": "Drag to change end date",
    "duration_suffix": "d",
}


def resolve_labels(
    locale: str = "pt-BR", overrides: Mapping[str, str] | None = None
) -> dict[str, str]:
    """Builds the UI label dictionary based on locale and optional user overrides."""
    base = DEFAULT_LABELS_EN if locale.lower().startswith("en") else DEFAULT_LABELS_PT
    merged = dict(base)
    if overrides:
        merged.update(overrides)
    return merged


@dataclass(frozen=True)
class GanttChange:
    """Describes the most recent drag or resize interaction performed by the user."""

    task_id: str
    task_name: str
    action: ChangeAction
    old_start: str
    old_end: str
    new_start: str
    new_end: str

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> GanttChange:
        return cls(
            task_id=str(payload.get("task_id", "")),
            task_name=str(payload.get("task_name", "")),
            action=payload.get("action", "move"),
            old_start=str(payload.get("old_start", "")),
            old_end=str(payload.get("old_end", "")),
            new_start=str(payload.get("new_start", "")),
            new_end=str(payload.get("new_end", "")),
        )


@dataclass(frozen=True)
class GanttResult:
    """Return value of ``st_gantt``.

    Attributes
    ----------
    df : pd.DataFrame
        Updated DataFrame preserving original column names, extra columns,
        original index, and date column dtypes from the input DataFrame.
    tasks : list[dict[str, Any]]
        Updated task list in normalized Gantt format (``id``, ``name``, ``start``,
        ``end``, plus optional ``group``, ``progress``, ``color`` when configured).
    changed : bool
        ``True`` when the chart has user drag/resize changes applied relative to
        the input data.
    last_change : GanttChange or None
        Metadata about the most recent move/resize interaction, if any.
    event_id : str or None
        Unique identifier of the latest frontend interaction event.
    """

    df: pd.DataFrame
    tasks: list[dict[str, Any]]
    changed: bool
    last_change: GanttChange | None = None
    event_id: str | None = None

    def to_json(self, path: str | Path | None = None, *, indent: int = 2) -> str:
        """Serializes ``self.tasks`` to JSON, optionally writing it to ``path``."""
        content = json.dumps(self.tasks, indent=indent, ensure_ascii=False)
        if path is not None:
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        return content

    def to_csv(self, path: str | Path | None = None, *, index: bool = False) -> str:
        """Serializes ``self.df`` to CSV, optionally writing it to ``path``."""
        content = self.df.to_csv(index=index)
        if path is not None:
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        return content
