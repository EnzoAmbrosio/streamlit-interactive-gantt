# Changelog

Todas as mudanças relevantes deste projeto serão documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o versionamento segue [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [0.2.0] - 2026-12-08

### Adicionado
- Retorno estruturado `GanttResult` com `.df`, `.tasks`, `.changed`, `.last_change` (`GanttChange`), `.to_json()` e `.to_csv()`.
- Preservação fiel no round-trip com `pandas`: nomes originais de colunas, colunas extras, índice original e tipos de data (`datetime64`, `datetime64[tz]`, `datetime.date`, `str`).
- Colunas opcionais configuráveis (`id_col`, `group_col`, `progress_col`, `color_col`) desabilitadas por padrão (`None`).
- Configurações adicionais de layout e internacionalização (`show_toolbar`, `show_dates_in_sidebar`, `sidebar_width`, `color_palette`, `color_map`, `locale`, `labels`).
- Suíte de testes automatizados com `pytest` e marcador de tipagem `py.typed`.
- Exemplo mínimo em `main.py` e workflows de CI/publicação no GitHub Actions.

## [0.1.0] - 2026-12-06

### Adicionado
- Versão inicial do componente customizado de Gantt Chart para Streamlit com drag-and-drop (mover e redimensionar blocos) e página interativa de exemplo (`app.py`).
