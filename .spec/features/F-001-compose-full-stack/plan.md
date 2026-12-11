# F-001 — Plano

Tarefas (todas na worktree única da spec, pipeline sequencial):

- T-COMPOSE — `docker-compose.yaml` com infra + backend + worker + frontend, portas e `depends_on`/healthcheck (AC-001, AC-002, AC-004)
- T-DOCKER — `Dockerfile` raiz (backend/worker) e `frontend/Dockerfile` (AC-003)
- T-ENV — Wiring de env do compose: nomes de serviço, `host.docker.internal` p/ Ollama, frontend `NEXT_PUBLIC_API_URL`/`NEXTAUTH_URL`, `env_file: .env` (AC-008)
- T-SECRETS — Sem credencial hardcoded; interpolação `${VAR:-default}` no compose; segredos só via `.env` (AC-005)
- T-ENV — `.env.example` raiz documentando variáveis do compose (AC-006)
- T-TEST — `tests/test_compose_stack.py` valida estrutura do compose via pytest sem Docker (AC-007)
- T-DOCS — `docs/features/F-001-compose-full-stack.md` + README com subida/endpoints/Ollama (AC-009)

Dependências: T-COMPOSE → T-DOCKER → T-ENV/T-SECRETS → T-TEST → T-DOCS.
Paralelismo: nenhum (feature única, sequencial).
