# Streamlit Gantt Chart Component

Componente customizado de **Gantt Chart** para Streamlit com suporte a **drag-and-drop** (mover blocos e redimensionar início/término pelas bordas), configuração flexível de dados de entrada e salvamento persistente das alterações.

## Como executar

```bash
uv sync
uv run streamlit run app.py
```

## Funcionalidades

- **Drag & Drop interativo** (habilitável via parâmetro `draggable=True/False`):
  - Arraste o corpo do bloco para mover as datas mantendo a duração.
  - Arraste a borda esquerda ou direita para aumentar/diminuir o período.
  - Tooltip em tempo real com datas e duração durante o arraste.
  - Visualização por **Dia**, **Semana** ou **Mês** + botão **Hoje**.
- **Configuração de dados de entrada**:
  - Aceita `list[dict]` ou `pandas.DataFrame` com mapeamento configurável de colunas (`id_col`, `name_col`, `start_col`, `end_col`, `progress_col`, `color_col`, `group_col`).
  - Na página de exemplo (`app.py`): edição direta via tabela interativa (`st.data_editor`) e importação de JSON/CSV.
- **Salvamento das alterações**:
  - Persistência local em `data/tasks.json` (carregado automaticamente ao abrir o app).
  - Descarte de alterações não salvas e exportação em JSON ou CSV.

## Desenvolvimento do Frontend (opcional)

O build já está compilado em `streamlit_gantt/frontend/dist/`. Caso queira modificar o componente React/TypeScript:

```bash
cd streamlit_gantt/frontend
npm install
npm run build
```
