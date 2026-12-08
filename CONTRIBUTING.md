# Contribuindo

Obrigado pelo interesse em contribuir!

## Pré-requisitos

- Python 3.10+
- [`uv`](https://docs.astral.sh/uv/)
- Node.js 20+ (apenas se for editar o frontend React/TypeScript)

## Setup local

```bash
uv sync --group dev
uv run pytest
```

Para rodar os exemplos:

```bash
uv run streamlit run main.py   # exemplo mínimo
uv run streamlit run app.py    # app completo com editor e salvamento
```

## Desenvolvimento do frontend

Para testar alterações no frontend com hot-reload:

1. Inicie o servidor Vite:
   ```bash
   cd streamlit_gantt/frontend
   npm install
   npm run dev
   ```
2. Em outro terminal, rode o Streamlit apontando para o servidor de dev:
   ```bash
   # PowerShell
   $env:STREAMLIT_GANTT_DEV="1"
   uv run streamlit run app.py
   ```
3. Antes de abrir um PR, gere o build de produção:
   ```bash
   cd streamlit_gantt/frontend
   npm run build
   ```

## Build do pacote Python

```bash
uv build
```
