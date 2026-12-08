from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from streamlit_gantt import (
    GanttChange,
    load_tasks_json,
    save_tasks_json,
    st_gantt,
)

DATA_FILE = Path(__file__).resolve().parent / "data" / "tasks.json"


def build_default_df() -> pd.DataFrame:
    today = date.today()
    return pd.DataFrame(
        [
            {
                "id": "t1",
                "name": "Levantamento de requisitos",
                "group": "Planejamento",
                "start": today - timedelta(days=2),
                "end": today + timedelta(days=1),
                "progress": 100,
                "color": "#3b82f6",
            },
            {
                "id": "t2",
                "name": "Protótipo e UI/UX",
                "group": "Design",
                "start": today + timedelta(days=1),
                "end": today + timedelta(days=5),
                "progress": 65,
                "color": "#8b5cf6",
            },
            {
                "id": "t3",
                "name": "API e Banco de Dados",
                "group": "Backend",
                "start": today + timedelta(days=3),
                "end": today + timedelta(days=10),
                "progress": 40,
                "color": "#10b981",
            },
            {
                "id": "t4",
                "name": "Componente Interativo Frontend",
                "group": "Frontend",
                "start": today + timedelta(days=6),
                "end": today + timedelta(days=13),
                "progress": 20,
                "color": "#f59e0b",
            },
            {
                "id": "t5",
                "name": "Testes e QA",
                "group": "Qualidade",
                "start": today + timedelta(days=12),
                "end": today + timedelta(days=16),
                "progress": 0,
                "color": "#ec4899",
            },
            {
                "id": "t6",
                "name": "Deploy em Produção",
                "group": "Release",
                "start": today + timedelta(days=17),
                "end": today + timedelta(days=19),
                "progress": 0,
                "color": "#06b6d4",
            },
        ]
    )


def coerce_editor_df(df: pd.DataFrame) -> pd.DataFrame:
    """Ensures date columns use datetime.date for clean st.data_editor compatibility."""
    out = df.copy()
    for col in ("start", "end"):
        if col in out.columns:
            out[col] = pd.to_datetime(out[col], errors="coerce").dt.date
    if "progress" in out.columns:
        out["progress"] = pd.to_numeric(out["progress"], errors="coerce").fillna(0).astype(int)
    for col in ("id", "name", "group", "color"):
        if col in out.columns:
            out[col] = out[col].fillna("").astype(str)
    return out


def load_initial_df() -> pd.DataFrame:
    if DATA_FILE.exists():
        try:
            loaded = load_tasks_json(DATA_FILE)
            if not loaded.empty and {"name", "start", "end"}.issubset(loaded.columns):
                return coerce_editor_df(loaded)
        except Exception:
            pass
    return build_default_df()


def init_state() -> None:
    if "df" not in st.session_state:
        initial = load_initial_df()
        st.session_state.df = initial.copy()
        st.session_state.saved_df = initial.copy()
    if "last_change" not in st.session_state:
        st.session_state.last_change = None
    if "editor_version" not in st.session_state:
        st.session_state.editor_version = 0


def has_unsaved_changes() -> bool:
    return not st.session_state.df.equals(st.session_state.saved_df)


def format_change_message(change: GanttChange) -> str:
    action_labels = {
        "move": "movida",
        "resize-start": "início ajustado",
        "resize-end": "término ajustado",
    }
    action = action_labels.get(change.action, "atualizada")
    return (
        f"**{change.task_name or change.task_id}** ({action}): "
        f"`{change.old_start} → {change.old_end}` virou "
        f"`{change.new_start} → {change.new_end}`"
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

    df_current: pd.DataFrame = st.session_state.df
    available_cols = list(df_current.columns)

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

        st.subheader("Campos opcionais")
        use_group = st.toggle(
            "Usar coluna de grupo",
            value="group" in available_cols,
            disabled="group" not in available_cols,
        )
        use_progress = st.toggle(
            "Usar coluna de progresso",
            value="progress" in available_cols,
            disabled="progress" not in available_cols,
        )
        use_color = st.toggle(
            "Usar coluna de cor",
            value="color" in available_cols,
            disabled="color" not in available_cols,
        )

        st.subheader("Aparência")
        show_toolbar = st.toggle("Exibir barra superior", value=True)
        show_dates_in_sidebar = st.toggle("Datas na lateral", value=True)
        show_today = st.toggle("Linha de hoje", value=True)
        sidebar_width = st.slider("Largura lateral (px)", min_value=160, max_value=360, value=250, step=10)
        row_height = st.slider("Altura da linha (px)", min_value=34, max_value=64, value=46, step=2)

        st.divider()
        st.subheader("📂 Importar dados")
        uploaded = st.file_uploader(
            "Carregar JSON ou CSV",
            type=["json", "csv"],
            help="Colunas obrigatórias: name, start, end. Opcionais: id, group, progress, color (ou extras).",
        )
        if uploaded is not None:
            if st.button("Aplicar arquivo importado", use_container_width=True):
                try:
                    if uploaded.name.lower().endswith(".json"):
                        imported = pd.read_json(uploaded)
                    else:
                        imported = pd.read_csv(uploaded)
                    st.session_state.df = coerce_editor_df(imported)
                    st.session_state.last_change = None
                    st.session_state.editor_version += 1
                    st.toast(f"{len(imported)} tarefas importadas!", icon="📂")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao importar arquivo: {exc}")

        if st.button("Restaurar dados de exemplo", use_container_width=True):
            st.session_state.df = build_default_df()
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
            save_tasks_json(st.session_state.df, DATA_FILE)
            st.session_state.saved_df = st.session_state.df.copy()
            st.toast(f"Alterações salvas em {DATA_FILE.relative_to(Path.cwd())}", icon="💾")
            st.rerun()

    with col_discard:
        if st.button(
            "↩️ Descartar",
            disabled=not unsaved,
            use_container_width=True,
        ):
            st.session_state.df = st.session_state.saved_df.copy()
            st.session_state.last_change = None
            st.session_state.editor_version += 1
            st.toast("Alterações descartadas.", icon="↩️")
            st.rerun()

    # Componente Gantt (recebe DataFrame diretamente e retorna GanttResult com .df atualizado!)
    result = st_gantt(
        st.session_state.df,
        name_col="name",
        start_col="start",
        end_col="end",
        id_col="id" if "id" in available_cols else None,
        group_col="group" if use_group else None,
        progress_col="progress" if use_progress else None,
        color_col="color" if use_color else None,
        draggable=draggable,
        view_mode=view_mode,
        show_today=show_today,
        show_toolbar=show_toolbar,
        show_dates_in_sidebar=show_dates_in_sidebar,
        sidebar_width=sidebar_width,
        row_height=row_height,
        key="main_gantt",
    )

    if result.changed:
        st.session_state.df = result.df
        st.session_state.last_change = result.last_change
        st.session_state.editor_version += 1
        st.rerun()

    with col_json:
        st.download_button(
            "⬇️ JSON",
            data=result.to_json().encode("utf-8"),
            file_name="gantt_tasks.json",
            mime="application/json",
            use_container_width=True,
        )

    with col_csv:
        st.download_button(
            "⬇️ CSV",
            data=result.to_csv(index=False).encode("utf-8"),
            file_name="gantt_tasks.csv",
            mime="text/csv",
            use_container_width=True,
        )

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
        column_config = {
            "name": st.column_config.TextColumn("Tarefa", width="large", required=True),
            "start": st.column_config.DateColumn("Início", format="DD/MM/YYYY", required=True),
            "end": st.column_config.DateColumn("Término", format="DD/MM/YYYY", required=True),
        }
        if "id" in available_cols:
            column_config["id"] = st.column_config.TextColumn("ID", width="small")
        if "group" in available_cols:
            column_config["group"] = st.column_config.TextColumn("Grupo", width="medium")
        if "progress" in available_cols:
            column_config["progress"] = st.column_config.NumberColumn(
                "Progresso (%)", min_value=0, max_value=100, step=5, format="%d%%"
            )
        if "color" in available_cols:
            column_config["color"] = st.column_config.TextColumn(
                "Cor (hex)", width="small", help="Ex: #3b82f6 (opcional)"
            )

        edited_df = st.data_editor(
            st.session_state.df,
            key=f"tasks_editor_{st.session_state.editor_version}",
            num_rows="dynamic",
            use_container_width=True,
            column_config=column_config,
        )

        submitted = st.form_submit_button("✅ Aplicar no gráfico", type="secondary")
        if submitted:
            st.session_state.df = coerce_editor_df(edited_df)
            st.session_state.last_change = None
            st.session_state.editor_version += 1
            st.toast("Dados aplicados ao Gantt!", icon="✅")
            st.rerun()


if __name__ == "__main__":
    main()
