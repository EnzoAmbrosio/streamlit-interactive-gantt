from __future__ import annotations

import json
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from streamlit_gantt import (
    load_tasks_json,
    normalize_tasks,
    save_tasks_json,
    st_gantt,
    tasks_to_dataframe,
)

DATA_FILE = Path(__file__).resolve().parent / "data" / "tasks.json"


def build_default_tasks() -> list[dict[str, Any]]:
    today = date.today()
    return [
        {
            "id": "t1",
            "name": "Levantamento de requisitos",
            "group": "Planejamento",
            "start": (today - timedelta(days=2)).isoformat(),
            "end": (today + timedelta(days=1)).isoformat(),
            "progress": 100,
            "color": "#3b82f6",
        },
        {
            "id": "t2",
            "name": "Protótipo e UI/UX",
            "group": "Design",
            "start": (today + timedelta(days=1)).isoformat(),
            "end": (today + timedelta(days=5)).isoformat(),
            "progress": 65,
            "color": "#8b5cf6",
        },
        {
            "id": "t3",
            "name": "API e Banco de Dados",
            "group": "Backend",
            "start": (today + timedelta(days=3)).isoformat(),
            "end": (today + timedelta(days=10)).isoformat(),
            "progress": 40,
            "color": "#10b981",
        },
        {
            "id": "t4",
            "name": "Componente Interativo Frontend",
            "group": "Frontend",
            "start": (today + timedelta(days=6)).isoformat(),
            "end": (today + timedelta(days=13)).isoformat(),
            "progress": 20,
            "color": "#f59e0b",
        },
        {
            "id": "t5",
            "name": "Testes e QA",
            "group": "Qualidade",
            "start": (today + timedelta(days=12)).isoformat(),
            "end": (today + timedelta(days=16)).isoformat(),
            "progress": 0,
            "color": "#ec4899",
        },
        {
            "id": "t6",
            "name": "Deploy em Produção",
            "group": "Release",
            "start": (today + timedelta(days=17)).isoformat(),
            "end": (today + timedelta(days=19)).isoformat(),
            "progress": 0,
            "color": "#06b6d4",
        },
    ]


def load_initial_tasks() -> list[dict[str, Any]]:
    if DATA_FILE.exists():
        try:
            return load_tasks_json(DATA_FILE)
        except Exception:
            pass
    return build_default_tasks()


def init_state() -> None:
    if "tasks" not in st.session_state:
        initial = load_initial_tasks()
        st.session_state.tasks = deepcopy(initial)
        st.session_state.saved_tasks = deepcopy(initial)
    if "last_event_id" not in st.session_state:
        st.session_state.last_event_id = None
    if "last_change" not in st.session_state:
        st.session_state.last_change = None
    if "editor_version" not in st.session_state:
        st.session_state.editor_version = 0


def has_unsaved_changes() -> bool:
    return st.session_state.tasks != st.session_state.saved_tasks


def format_change_message(change: dict[str, Any]) -> str:
    action_labels = {
        "move": "movida",
        "resize-start": "início ajustado",
        "resize-end": "término ajustado",
    }
    action = action_labels.get(change.get("action", ""), "atualizada")
    return (
        f"**{change.get('task_name', change.get('task_id'))}** ({action}): "
        f"`{change.get('old_start')} → {change.get('old_end')}` virou "
        f"`{change.get('new_start')} → {change.get('new_end')}`"
    )


def main() -> None:
    st.set_page_config(
        page_title="Gantt Chart Interativo — Streamlit",
        page_icon="📊",
        layout="wide",
    )

    init_state()

    st.title("📊 Gantt Chart Interativo")
    st.caption(
        "Arraste os blocos para mover datas, puxe as bordas esquerda/direita para "
        "redimensionar a duração e salve suas alterações."
    )

    # Sidebar — Configurações do componente
    with st.sidebar:
        st.header("⚙️ Configurações")
        draggable = st.toggle("Ativar Drag & Drop", value=True)
        view_mode = st.selectbox(
            "Escala inicial",
            options=["day", "week", "month"],
            format_func=lambda m: {"day": "Dia", "week": "Semana", "month": "Mês"}[m],
            index=0,
        )
        show_progress = st.toggle("Exibir progresso", value=True)
        show_today = st.toggle("Linha de hoje", value=True)
        row_height = st.slider("Altura da linha (px)", min_value=36, max_value=64, value=46, step=2)

        st.divider()
        st.subheader("📂 Importar dados")
        uploaded = st.file_uploader(
            "Carregar JSON ou CSV",
            type=["json", "csv"],
            help="Campos esperados: id, name, start, end (opcionais: group, progress, color).",
        )
        if uploaded is not None:
            if st.button("Aplicar arquivo importado", use_container_width=True):
                try:
                    if uploaded.name.lower().endswith(".json"):
                        raw = json.loads(uploaded.getvalue().decode("utf-8"))
                        imported = normalize_tasks(raw)
                    else:
                        df_csv = pd.read_csv(uploaded)
                        imported = normalize_tasks(df_csv)
                    st.session_state.tasks = imported
                    st.session_state.last_change = None
                    st.session_state.editor_version += 1
                    st.toast(f"{len(imported)} tarefas importadas!", icon="📂")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao importar arquivo: {exc}")

        if st.button("Restaurar dados de exemplo", use_container_width=True):
            st.session_state.tasks = build_default_tasks()
            st.session_state.last_change = None
            st.session_state.editor_version += 1
            st.toast("Dados de exemplo restaurados (clique em Salvar para persistir).", icon="🔄")
            st.rerun()

    # Barra de ações de salvamento e status
    unsaved = has_unsaved_changes()
    col_status, col_save, col_discard, col_json, col_csv = st.columns([2.6, 1.3, 1.3, 1.0, 1.0])

    with col_status:
        if unsaved:
            st.warning("Você possui alterações não salvas.", icon="⚠️")
        else:
            saved_info = f"Salvo em `{DATA_FILE.name}`" if DATA_FILE.exists() else "Sem alterações pendentes"
            st.success(saved_info, icon="✅")

    with col_save:
        if st.button(
            "💾 Salvar",
            type="primary",
            disabled=not unsaved and DATA_FILE.exists(),
            help="Salva as alterações em data/tasks.json",
            use_container_width=True,
        ):
            save_tasks_json(st.session_state.tasks, DATA_FILE)
            st.session_state.saved_tasks = deepcopy(st.session_state.tasks)
            st.toast(f"Alterações salvas em {DATA_FILE.relative_to(Path.cwd())}", icon="💾")
            st.rerun()

    with col_discard:
        if st.button(
            "↩️ Descartar",
            disabled=not unsaved,
            use_container_width=True,
        ):
            st.session_state.tasks = deepcopy(st.session_state.saved_tasks)
            st.session_state.last_change = None
            st.session_state.editor_version += 1
            st.toast("Alterações descartadas.", icon="↩️")
            st.rerun()

    with col_json:
        json_bytes = json.dumps(st.session_state.tasks, indent=2, ensure_ascii=False).encode("utf-8")
        st.download_button(
            "⬇️ JSON",
            data=json_bytes,
            file_name="gantt_tasks.json",
            mime="application/json",
            use_container_width=True,
        )

    with col_csv:
        csv_bytes = tasks_to_dataframe(st.session_state.tasks).to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ CSV",
            data=csv_bytes,
            file_name="gantt_tasks.csv",
            mime="text/csv",
            use_container_width=True,
        )

    # Componente Gantt
    gantt_result = st_gantt(
        st.session_state.tasks,
        draggable=draggable,
        view_mode=view_mode,
        show_progress=show_progress,
        show_today=show_today,
        row_height=row_height,
        key="main_gantt",
    )

    if gantt_result and gantt_result.get("event_id") != st.session_state.last_event_id:
        st.session_state.last_event_id = gantt_result["event_id"]
        st.session_state.tasks = normalize_tasks(gantt_result["tasks"])
        st.session_state.last_change = gantt_result.get("last_change")
        st.session_state.editor_version += 1
        st.rerun()

    if st.session_state.last_change:
        st.info(f"Última interação: {format_change_message(st.session_state.last_change)}")

    # Editor de dados de entrada
    st.divider()
    st.subheader("📝 Configurar dados de entrada")
    st.caption(
        "Adicione, remova ou edite tarefas diretamente na tabela abaixo e clique em "
        "**Aplicar no gráfico**."
    )

    with st.form("tasks_editor_form", border=False):
        df_current = tasks_to_dataframe(st.session_state.tasks)
        edited_df = st.data_editor(
            df_current,
            key=f"tasks_editor_{st.session_state.editor_version}",
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "id": st.column_config.TextColumn("ID", width="small", help="Identificador único"),
                "name": st.column_config.TextColumn("Tarefa", width="large", required=True),
                "group": st.column_config.TextColumn("Grupo", width="medium"),
                "start": st.column_config.DateColumn("Início", format="DD/MM/YYYY", required=True),
                "end": st.column_config.DateColumn("Término", format="DD/MM/YYYY", required=True),
                "progress": st.column_config.NumberColumn(
                    "Progresso (%)", min_value=0, max_value=100, step=5, format="%d%%"
                ),
                "color": st.column_config.TextColumn(
                    "Cor (hex)", width="small", help="Ex: #3b82f6 (opcional)"
                ),
            },
        )

        submitted = st.form_submit_button("✅ Aplicar no gráfico", type="secondary")
        if submitted:
            updated = normalize_tasks(edited_df)
            st.session_state.tasks = updated
            st.session_state.last_change = None
            st.session_state.editor_version += 1
            st.toast("Dados aplicados ao Gantt!", icon="✅")
            st.rerun()


if __name__ == "__main__":
    main()
