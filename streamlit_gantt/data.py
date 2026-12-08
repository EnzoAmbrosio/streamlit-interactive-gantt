from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal, Mapping, Sequence

import pandas as pd

DateColumnKind = Literal["datetime", "datetime_tz", "date", "string"]


@dataclass
class PreparedGanttData:
    """Internal snapshot linking normalized Gantt tasks back to the source DataFrame."""

    source_df: pd.DataFrame
    tasks: list[dict[str, Any]]
    task_id_to_pos: dict[str, int]
    start_col: str
    end_col: str
    start_kind: DateColumnKind
    end_kind: DateColumnKind
    start_tz: Any
    end_tz: Any
    input_signature: str


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        res = pd.isna(value)
        if isinstance(res, (bool,)):
            return res
        return bool(res)
    except Exception:
        return False


def _to_iso_date(value: Any, fallback: str) -> str:
    """Normalizes date/datetime/Timestamp/string values to YYYY-MM-DD."""
    if _is_missing(value):
        return fallback
    if isinstance(value, pd.Timestamp):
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
        if _is_missing(parsed):
            return fallback
        return parsed.strftime("%Y-%m-%d")
    except Exception:
        return fallback


def _detect_date_column_kind(series: pd.Series) -> tuple[DateColumnKind, Any]:
    """Inspects a pandas Series to preserve its date dtype during round-trip updates."""
    dtype = series.dtype
    if isinstance(dtype, pd.DatetimeTZDtype):
        return "datetime_tz", dtype.tz
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "datetime", None

    non_null = series.dropna()
    if len(non_null) > 0:
        first = non_null.iloc[0]
        if isinstance(first, pd.Timestamp):
            if first.tzinfo is not None:
                return "datetime_tz", first.tzinfo
            return "datetime", None
        if isinstance(first, datetime):
            return "datetime", None
        if isinstance(first, date):
            return "date", None

    return "string", None


def _coerce_iso_to_column_value(iso_str: str, kind: DateColumnKind, tz: Any = None) -> Any:
    """Converts a YYYY-MM-DD string back to the column's original Python/pandas type."""
    if kind == "datetime_tz":
        ts = pd.Timestamp(iso_str)
        return ts.tz_localize(tz) if tz is not None else ts
    if kind == "datetime":
        return pd.Timestamp(iso_str)
    if kind == "date":
        return date.fromisoformat(iso_str)
    return iso_str


def _validate_dataframe_columns(
    df: pd.DataFrame,
    *,
    required_cols: Sequence[str],
    optional_cols: Sequence[str | None],
) -> None:
    available = list(df.columns)
    missing_required = [col for col in required_cols if col not in df.columns]
    if missing_required:
        raise ValueError(
            f"Coluna(s) obrigatória(s) não encontrada(s) no DataFrame: {missing_required}. "
            f"Colunas disponíveis: {available}"
        )

    missing_optional = [
        col for col in optional_cols if col is not None and col not in df.columns
    ]
    if missing_optional:
        raise ValueError(
            f"Coluna(s) opcional(is) configurada(s) não encontrada(s) no DataFrame: "
            f"{missing_optional}. Colunas disponíveis: {available}. "
            f"Passe None para desabilitar uma coluna opcional."
        )


def _compute_signature(tasks: Sequence[Mapping[str, Any]]) -> str:
    serialized = json.dumps(tasks, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]


def normalize_tasks(
    data: pd.DataFrame | Sequence[Mapping[str, Any]],
    *,
    name_col: str = "name",
    start_col: str = "start",
    end_col: str = "end",
    id_col: str | None = None,
    group_col: str | None = None,
    progress_col: str | None = None,
    color_col: str | None = None,
    color_map: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Converts a DataFrame or sequence of dicts into normalized Gantt task dicts.

    Only optional fields whose column parameter is specified (not ``None``) are
    included in the output tasks.
    """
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
    return prepared.tasks


def prepare_gantt_input(
    data: pd.DataFrame | Sequence[Mapping[str, Any]],
    *,
    name_col: str = "name",
    start_col: str = "start",
    end_col: str = "end",
    id_col: str | None = None,
    group_col: str | None = None,
    progress_col: str | None = None,
    color_col: str | None = None,
    color_map: Mapping[str, str] | None = None,
) -> PreparedGanttData:
    """Validates and normalizes DataFrame or dict-list input for the Gantt component."""
    if isinstance(data, pd.DataFrame):
        source_df = data.copy()
        if not source_df.empty or len(source_df.columns) > 0:
            _validate_dataframe_columns(
                source_df,
                required_cols=[name_col, start_col, end_col],
                optional_cols=[id_col, group_col, progress_col, color_col],
            )
        else:
            # Completely empty pd.DataFrame() with no columns
            source_df = pd.DataFrame(columns=[name_col, start_col, end_col])
    else:
        records = [dict(item) for item in data]
        if records:
            source_df = pd.DataFrame(records)
            for col in (name_col, start_col, end_col):
                if col not in source_df.columns:
                    raise ValueError(
                        f"Campo obrigatório '{col}' não encontrado nos dados de entrada. "
                        f"Campos disponíveis: {list(source_df.columns)}"
                    )
        else:
            cols = [name_col, start_col, end_col]
            for opt in (id_col, group_col, progress_col, color_col):
                if opt is not None and opt not in cols:
                    cols.append(opt)
            source_df = pd.DataFrame(columns=cols)

    start_kind, start_tz = _detect_date_column_kind(source_df[start_col])
    end_kind, end_tz = _detect_date_column_kind(source_df[end_col])

    today_str = date.today().isoformat()
    tasks: list[dict[str, Any]] = []
    task_id_to_pos: dict[str, int] = {}
    used_ids: set[str] = set()

    for pos, (idx_label, row) in enumerate(source_df.iterrows()):
        raw_id = row[id_col] if (id_col is not None and id_col in source_df.columns) else None
        if not _is_missing(raw_id) and str(raw_id).strip():
            candidate_id = str(raw_id).strip()
        else:
            candidate_id = f"row-{pos}"

        # Ensure unique task IDs even if user's id_col has duplicates
        task_id = candidate_id
        suffix = 2
        while task_id in used_ids:
            task_id = f"{candidate_id}-{suffix}"
            suffix += 1
        used_ids.add(task_id)
        task_id_to_pos[task_id] = pos

        raw_name = row[name_col]
        name = (
            str(raw_name).strip()
            if not _is_missing(raw_name) and str(raw_name).strip()
            else f"Tarefa {pos + 1}"
        )

        start_str = _to_iso_date(row[start_col], today_str)
        end_str = _to_iso_date(row[end_col], start_str)
        if end_str < start_str:
            end_str = start_str

        task: dict[str, Any] = {
            "id": task_id,
            "name": name,
            "start": start_str,
            "end": end_str,
        }

        group_val: str | None = None
        if group_col is not None and group_col in source_df.columns:
            raw_group = row[group_col]
            if not _is_missing(raw_group) and str(raw_group).strip():
                group_val = str(raw_group).strip()
                task["group"] = group_val

        if progress_col is not None and progress_col in source_df.columns:
            raw_prog = row[progress_col]
            if not _is_missing(raw_prog):
                try:
                    task["progress"] = int(max(0, min(100, round(float(raw_prog)))))
                except (ValueError, TypeError):
                    task["progress"] = 0
            else:
                task["progress"] = 0

        color_val: str | None = None
        if color_col is not None and color_col in source_df.columns:
            raw_color = row[color_col]
            if not _is_missing(raw_color) and str(raw_color).strip():
                color_val = str(raw_color).strip()

        if color_val is None and color_map and group_val and group_val in color_map:
            color_val = str(color_map[group_val]).strip()

        if color_val:
            task["color"] = color_val

        tasks.append(task)
        _ = idx_label  # index preserved automatically via source_df

    signature = _compute_signature(tasks)

    return PreparedGanttData(
        source_df=source_df,
        tasks=tasks,
        task_id_to_pos=task_id_to_pos,
        start_col=start_col,
        end_col=end_col,
        start_kind=start_kind,
        end_kind=end_kind,
        start_tz=start_tz,
        end_tz=end_tz,
        input_signature=signature,
    )


def apply_task_updates_to_dataframe(
    prepared: PreparedGanttData, updated_tasks: Sequence[Mapping[str, Any]]
) -> pd.DataFrame:
    """Applies drag/resize date updates onto a copy of the original DataFrame.

    Preserves original column names, extra columns, index, and date dtypes.
    """
    result_df = prepared.source_df.copy()
    if result_df.empty:
        return result_df

    start_col_idx = result_df.columns.get_loc(prepared.start_col)
    end_col_idx = result_df.columns.get_loc(prepared.end_col)

    for task in updated_tasks:
        task_id = str(task.get("id", ""))
        pos = prepared.task_id_to_pos.get(task_id)
        if pos is None:
            continue

        new_start = _to_iso_date(task.get("start"), "")
        new_end = _to_iso_date(task.get("end"), new_start)
        if new_start:
            result_df.iloc[pos, start_col_idx] = _coerce_iso_to_column_value(
                new_start, prepared.start_kind, prepared.start_tz
            )
        if new_end:
            result_df.iloc[pos, end_col_idx] = _coerce_iso_to_column_value(
                new_end, prepared.end_kind, prepared.end_tz
            )

    return result_df


def tasks_to_dataframe(
    tasks: Sequence[Mapping[str, Any]],
    *,
    include_optional: bool = False,
) -> pd.DataFrame:
    """Converts a list of Gantt task dicts into a clean pandas DataFrame.

    Only includes optional columns (``group``, ``progress``, ``color``) if they
    appear in the input tasks or if ``include_optional=True``.
    """
    base_cols = ["id", "name", "start", "end"]
    optional_cols = ["group", "progress", "color"]

    if not tasks:
        cols = base_cols + optional_cols if include_optional else base_cols
        return pd.DataFrame(columns=cols)

    df = pd.DataFrame(tasks)
    for col in base_cols:
        if col not in df.columns:
            df[col] = ""

    df["start"] = pd.to_datetime(df["start"]).dt.date
    df["end"] = pd.to_datetime(df["end"]).dt.date

    present_optional = [
        col for col in optional_cols if include_optional or col in df.columns
    ]
    for col in present_optional:
        if col not in df.columns:
            df[col] = 0 if col == "progress" else ""
        if col == "progress":
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        else:
            df[col] = df[col].fillna("").astype(str)

    ordered = ["id", "name"]
    if "group" in present_optional:
        ordered.append("group")
    ordered.extend(["start", "end"])
    if "progress" in present_optional:
        ordered.append("progress")
    if "color" in present_optional:
        ordered.append("color")

    extra = [c for c in df.columns if c not in ordered]
    return df[ordered + extra]


def save_tasks_json(
    data: pd.DataFrame | Sequence[Mapping[str, Any]],
    filepath: str | Path,
) -> Path:
    """Persists a DataFrame or list of task dicts to a JSON file on disk."""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, pd.DataFrame):
        records = data.copy()
        for col in records.columns:
            if pd.api.types.is_datetime64_any_dtype(records[col]):
                records[col] = records[col].dt.strftime("%Y-%m-%d")
            else:
                records[col] = records[col].apply(
                    lambda v: v.isoformat() if isinstance(v, (date, datetime)) else v
                )
        payload = records.to_dict(orient="records")
    else:
        payload = [
            {
                k: (v.isoformat() if isinstance(v, (date, datetime)) else v)
                for k, v in item.items()
            }
            for item in data
        ]
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_tasks_json(filepath: str | Path) -> pd.DataFrame:
    """Loads tasks from a JSON file on disk into a pandas DataFrame."""
    path = Path(filepath)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("O arquivo JSON deve conter uma lista de tarefas.")
    return pd.DataFrame(raw)
