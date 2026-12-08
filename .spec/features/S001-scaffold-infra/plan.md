# S001 — Plano

Tarefas (todas na worktree única da spec, pipeline sequencial):

- T-SKEL — estrutura de pastas `app/**` + `pyproject.toml` (AC-001)
- T-CONF — `app/config/settings.py` (Pydantic Settings) + `.env.example` (AC-002)
- T-API — `app/main.py` + `GET /health` (AC-003)
- T-TEST — `tests/smoke/test_health.py` via pytest (AC-004)

Dependências: T-SKEL → T-CONF → T-API → T-TEST.
Paralelismo: nenhum nesta spec (base mínima, sequencial).