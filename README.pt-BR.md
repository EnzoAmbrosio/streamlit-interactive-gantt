# streamlit-interactive-gantt

[![PyPI version](https://img.shields.io/pypi/v/streamlit-interactive-gantt.svg)](https://pypi.org/project/streamlit-interactive-gantt/)
[![Python versions](https://img.shields.io/pypi/pyversions/streamlit-interactive-gantt.svg)](https://pypi.org/project/streamlit-interactive-gantt/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | **Português (Brasil)**

Componente customizado de **Gantt Chart interativo** para **Streamlit** com **drag-and-drop** (mover blocos e redimensionar datas pelas bordas) e compatibilidade nativa com **pandas**.

## Principais recursos

- **Drag & Drop interativo** (opcional via `draggable=True/False`):
  - Arraste o corpo do bloco para mover datas mantendo a duração.
  - Arraste a borda esquerda ou direita para ajustar início/término.
  - Tooltip em tempo real com datas e duração durante a interação.
- **Compatibilidade total com `pandas`**:
  - Apenas 3 colunas são obrigatórias (`name`, `start`, `end` — ou qualquer nome configurado).
  - Colunas opcionais (`id`, `group`, `progress`, `color`) são desativadas por padrão (`None`).
  - O retorno `resultado.df` preserva **nomes originais das colunas**, **colunas extras**, **índice original** e **tipos de data** (`datetime64`, `datetime64[tz]`, `datetime.date` ou `str`).
- **Configurável e leve**:
  - Escalas **Dia**, **Semana** e **Mês**, linha de **Hoje**, barra de ferramentas opcional, largura da lateral configurável, paleta/mapa de cores, suporte a `pt-BR` / `en-US` e adaptação automática ao tema claro/escuro do Streamlit.
  - Frontend React/TypeScript já compilado no pacote (sem necessidade de Node.js para usar).

## Instalação

```bash
pip install streamlit-interactive-gantt
```

Ou com [`uv`](https://docs.astral.sh/uv/):

```bash
uv add streamlit-interactive-gantt
```

## Uso rápido (exemplo mínimo)

```python
import pandas as pd
import streamlit as st
from streamlit_gantt import st_gantt

df = pd.DataFrame({
    "tarefa": ["Planejamento", "Desenvolvimento", "Testes", "Deploy"],
    "inicio": pd.to_datetime(["2026-12-08", "2026-12-11", "2026-12-17", "2026-12-21"]),
    "fim": pd.to_datetime(["2026-12-10", "2026-12-16", "2026-12-20", "2026-12-22"]),
    "responsavel": ["Ana", "Bruno", "Carla", "Diego"],  # colunas extras são preservadas
})

resultado = st_gantt(df, name_col="tarefa", start_col="inicio", end_col="fim")

st.dataframe(resultado.df)

st.download_button(
    "Baixar CSV",
    data=resultado.to_csv(index=False),
    file_name="cronograma.csv",
    mime="text/csv",
)
```

## Retorno (`GanttResult`)

`st_gantt(...)` sempre retorna um objeto `GanttResult`:

| Atributo / Método | Descrição |
| --- | --- |
| `df` | `pd.DataFrame` atualizado preservando schema, colunas extras, índice e tipos de data. |
| `tasks` | Lista normalizada de dicionários das tarefas. |
| `changed` | `True` quando há alterações de drag/resize aplicadas sobre os dados de entrada. |
| `last_change` | `GanttChange` com `task_id`, `task_name`, `action`, `old_start`, `old_end`, `new_start`, `new_end`. |
| `event_id` | Identificador único da última interação do usuário. |
| `to_json(path=None)` | Retorna JSON ou salva em arquivo quando `path` é informado. |
| `to_csv(path=None, index=False)` | Retorna CSV ou salva em arquivo quando `path` é informado. |

## Configuração completa

```python
resultado = st_gantt(
    df,
    # Colunas obrigatórias
    name_col="tarefa",
    start_col="inicio",
    end_col="fim",
    # Colunas opcionais (None desabilita)
    id_col=None,
    group_col="equipe",
    progress_col="progresso",
    color_col=None,
    color_map={"Backend": "#10b981", "Design": "#8b5cf6"},
    # Comportamento e aparência
    draggable=True,
    view_mode="day",              # "day" | "week" | "month"
    show_progress=None,           # padrão: True se progress_col != None
    show_today=True,
    show_toolbar=True,
    show_dates_in_sidebar=True,
    sidebar_width=250,
    row_height=46,
    height=None,
    color_palette=None,
    locale="pt-BR",               # "pt-BR" | "en-US"
    labels={"task_header": "Entrega"},
    key="meu_gantt",
)
```

## Executando os exemplos deste repositório

```bash
uv sync
uv run streamlit run main.py   # exemplo mínimo
uv run streamlit run app.py    # app completo com tabela editável, importação e salvamento
```

## Testes e desenvolvimento

Veja [CONTRIBUTING.md](CONTRIBUTING.md) para instruções de testes, desenvolvimento do frontend e build do pacote.

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE) para mais detalhes.
