from __future__ import annotations

from datetime import date
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

from streamlit_gantt import (
    GanttChange,
    GanttResult,
    load_tasks_json,
    normalize_tasks,
    resolve_labels,
    save_tasks_json,
    st_gantt,
    tasks_to_dataframe,
)
from streamlit_gantt.data import apply_task_updates_to_dataframe, prepare_gantt_input


def test_minimal_three_column_dataframe_without_optional_fields() -> None:
    df = pd.DataFrame(
        {
            "name": ["Setup", "Deploy"],
            "start": ["2026-12-01", "2026-12-05"],
            "end": ["2026-12-04", "2026-12-08"],
        }
    )

    prepared = prepare_gantt_input(df)

    assert len(prepared.tasks) == 2
    assert prepared.tasks[0] == {
        "id": "row-0",
        "name": "Setup",
        "start": "2026-12-01",
        "end": "2026-12-04",
    }
    # Optional fields must NOT be injected when not configured
    for optional_key in ("group", "progress", "color"):
        assert optional_key not in prepared.tasks[0]


def test_group_column_is_optional_even_when_present_in_dataframe() -> None:
    df = pd.DataFrame(
        {
            "name": ["Tarefa A"],
            "start": ["2026-12-01"],
            "end": ["2026-12-03"],
            "group": ["Backend"],
        }
    )

    # Default: group_col=None -> group is ignored
    tasks_without_group = normalize_tasks(df)
    assert "group" not in tasks_without_group[0]

    # Explicit opt-in: group_col="group" -> group is included
    tasks_with_group = normalize_tasks(df, group_col="group")
    assert tasks_with_group[0]["group"] == "Backend"


def test_custom_columns_extra_columns_and_custom_index_roundtrip() -> None:
    df = pd.DataFrame(
        {
            "tarefa": ["Fase 1", "Fase 2"],
            "inicio": pd.to_datetime(["2026-12-01", "2026-12-05"]),
            "fim": pd.to_datetime(["2026-12-04", "2026-12-10"]),
            "responsavel": ["Ana", "Bruno"],
            "orcamento": [1200.5, 3500.0],
        },
        index=["P-10", "P-20"],
    )

    prepared = prepare_gantt_input(
        df,
        name_col="tarefa",
        start_col="inicio",
        end_col="fim",
    )

    updated_tasks = [
        {**prepared.tasks[0], "start": "2026-12-02", "end": "2026-12-06"},
        prepared.tasks[1],
    ]
    updated_df = apply_task_updates_to_dataframe(prepared, updated_tasks)

    # Preserves columns, extra columns, index, and datetime64 dtype
    assert list(updated_df.columns) == ["tarefa", "inicio", "fim", "responsavel", "orcamento"]
    assert list(updated_df.index) == ["P-10", "P-20"]
    assert list(updated_df["responsavel"]) == ["Ana", "Bruno"]
    assert list(updated_df["orcamento"]) == [1200.5, 3500.0]
    assert pd.api.types.is_datetime64_any_dtype(updated_df["inicio"])
    assert updated_df.loc["P-10", "inicio"] == pd.Timestamp("2026-12-02")
    assert updated_df.loc["P-10", "fim"] == pd.Timestamp("2026-12-06")
    # Original df must remain untouched
    assert df.loc["P-10", "inicio"] == pd.Timestamp("2026-12-01")


def test_preserves_python_date_and_timezone_aware_dtypes() -> None:
    df_date = pd.DataFrame(
        {
            "name": ["A"],
            "start": [date(2026, 12, 1)],
            "end": [date(2026, 12, 5)],
        }
    )
    prep_date = prepare_gantt_input(df_date)
    out_date = apply_task_updates_to_dataframe(
        prep_date, [{**prep_date.tasks[0], "start": "2026-12-03", "end": "2026-12-07"}]
    )
    assert type(out_date.loc[0, "start"]) is date
    assert out_date.loc[0, "start"] == date(2026, 12, 3)

    df_tz = pd.DataFrame(
        {
            "name": ["B"],
            "start": pd.to_datetime(["2026-12-01"], utc=True),
            "end": pd.to_datetime(["2026-12-05"], utc=True),
        }
    )
    prep_tz = prepare_gantt_input(df_tz)
    out_tz = apply_task_updates_to_dataframe(
        prep_tz, [{**prep_tz.tasks[0], "start": "2026-12-02", "end": "2026-12-06"}]
    )
    assert isinstance(out_tz["start"].dtype, pd.DatetimeTZDtype)
    assert out_tz.loc[0, "start"] == pd.Timestamp("2026-12-02", tz="UTC")


def test_color_map_applies_by_group() -> None:
    df = pd.DataFrame(
        {
            "name": ["T1", "T2"],
            "start": ["2026-12-01", "2026-12-02"],
            "end": ["2026-12-03", "2026-12-04"],
            "equipe": ["Backend", "Design"],
        }
    )
    tasks = normalize_tasks(
        df,
        group_col="equipe",
        color_map={"Backend": "#10b981", "Design": "#8b5cf6"},
    )
    assert tasks[0]["color"] == "#10b981"
    assert tasks[1]["color"] == "#8b5cf6"


def test_missing_columns_raise_clear_value_error() -> None:
    df = pd.DataFrame({"titulo": ["A"], "inicio": ["2026-12-01"]})

    with pytest.raises(ValueError, match="obrigatória"):
        prepare_gantt_input(df)

    df_valid = pd.DataFrame(
        {"name": ["A"], "start": ["2026-12-01"], "end": ["2026-12-02"]}
    )
    with pytest.raises(ValueError, match="opcional"):
        prepare_gantt_input(df_valid, group_col="coluna_inexistente")


def test_empty_dataframe_and_end_before_start_normalization() -> None:
    empty_prep = prepare_gantt_input(pd.DataFrame())
    assert empty_prep.tasks == []

    df_inverted = pd.DataFrame(
        {"name": ["Invertida"], "start": ["2026-12-10"], "end": ["2026-12-05"]}
    )
    tasks = normalize_tasks(df_inverted)
    assert tasks[0]["start"] == "2026-12-10"
    assert tasks[0]["end"] == "2026-12-10"


def test_st_gantt_returns_gantt_result_and_handles_stale_events() -> None:
    df = pd.DataFrame(
        {
            "tarefa": ["A", "B"],
            "inicio": ["2026-12-01", "2026-12-05"],
            "fim": ["2026-12-03", "2026-12-08"],
            "dono": ["Carlos", "Maria"],
        }
    )
    prepared = prepare_gantt_input(df, name_col="tarefa", start_col="inicio", end_col="fim")

    # 1. No interaction yet -> changed=False, df preserved
    with patch("streamlit_gantt.component._component_func", return_value=None):
        res = st_gantt(df, name_col="tarefa", start_col="inicio", end_col="fim", key="t1")
        assert isinstance(res, GanttResult)
        assert res.changed is False
        assert res.df.equals(df)

    # 2. Matching drag payload -> changed=True, df updated with original schema
    drag_payload = {
        "tasks": [
            {**prepared.tasks[0], "start": "2026-12-02", "end": "2026-12-04"},
            prepared.tasks[1],
        ],
        "last_change": {
            "task_id": "row-0",
            "task_name": "A",
            "action": "move",
            "old_start": "2026-12-01",
            "old_end": "2026-12-03",
            "new_start": "2026-12-02",
            "new_end": "2026-12-04",
        },
        "event_id": "evt-1",
        "input_signature": prepared.input_signature,
    }
    with patch("streamlit_gantt.component._component_func", return_value=drag_payload):
        res = st_gantt(df, name_col="tarefa", start_col="inicio", end_col="fim", key="t1")
        assert res.changed is True
        assert isinstance(res.last_change, GanttChange)
        assert res.last_change.action == "move"
        assert res.df.loc[0, "inicio"] == "2026-12-02"
        assert res.df.loc[0, "dono"] == "Carlos"

    # 3. Stale payload after external input change -> ignored cleanly
    df_modified = df.copy()
    df_modified.loc[1, "tarefa"] = "B Editada"
    with patch("streamlit_gantt.component._component_func", return_value=drag_payload):
        res_stale = st_gantt(
            df_modified, name_col="tarefa", start_col="inicio", end_col="fim", key="t1"
        )
        assert res_stale.changed is False
        assert res_stale.df.loc[0, "inicio"] == "2026-12-01"


def test_json_csv_persistence_and_locale_labels(tmp_path: Path) -> None:
    df = pd.DataFrame(
        {
            "name": ["Task 1"],
            "start": [date(2026, 12, 1)],
            "end": [date(2026, 12, 4)],
            "owner": ["Alice"],
        }
    )
    json_path = tmp_path / "tasks.json"
    save_tasks_json(df, json_path)
    loaded = load_tasks_json(json_path)
    assert list(loaded.columns) == ["name", "start", "end", "owner"]
    assert loaded.loc[0, "owner"] == "Alice"

    res = GanttResult(df=df, tasks=normalize_tasks(df), changed=False)
    csv_path = tmp_path / "tasks.csv"
    res.to_csv(csv_path)
    assert "owner" in csv_path.read_text(encoding="utf-8")

    en_labels = resolve_labels("en-US", {"task_header": "Deliverable"})
    assert en_labels["task_header"] == "Deliverable"
    assert en_labels["today"] == "Today"

    minimal_df = tasks_to_dataframe(normalize_tasks(df))
    assert list(minimal_df.columns) == ["id", "name", "start", "end"]
