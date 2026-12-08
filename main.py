import pandas as pd
import streamlit as st

from streamlit_gantt import st_gantt

st.set_page_config(page_title="Gantt Mínimo", layout="wide")
st.title("Exemplo mínimo — Streamlit Gantt")

df = pd.DataFrame(
    {
        "tarefa": ["Planejamento", "Desenvolvimento", "Testes", "Deploy"],
        "inicio": pd.to_datetime(["2026-12-08", "2026-12-11", "2026-12-17", "2026-12-21"]),
        "fim": pd.to_datetime(["2026-12-10", "2026-12-16", "2026-12-20", "2026-12-22"]),
        "responsavel": ["Ana", "Bruno", "Carla", "Diego"],
    }
)

resultado = st_gantt(
    df,
    name_col="tarefa",
    start_col="inicio",
    end_col="fim",
    key="gantt_minimo",
)

st.subheader("DataFrame atualizado")
st.dataframe(resultado.df, use_container_width=True)

st.download_button(
    "Baixar CSV atualizado",
    data=resultado.to_csv(index=False),
    file_name="cronograma.csv",
    mime="text/csv",
)
