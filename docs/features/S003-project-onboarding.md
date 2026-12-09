# S003 — Onboarding de projetos

Feature que registra projetos na base e gera o índice de conhecimento por scan:
`POST /projects` (com `ProjectConfig`), `POST /projects/{id}/scan` (clone +
detecção de linguagem/framework + arquivos-chave), `GET/PUT
/projects/{id}/config`.

## Critérios de aceite implementados

- **AC-001** — `POST /projects` cria o projeto registrado na company (persistido), com `ProjectConfig` garantido. _(dono: T-PROJ)_
- **AC-002** — `POST /projects/{id}/scan` clona o repo-alvo e produz índice de conhecimento com arquivos-chave (README/`ARCHITECTURE.md`/`docs/`/`.spec/*.md`). _(dono: T-SCAN)_
- **AC-003** — O scan detecta linguagem/framework (`pyproject.toml`→python+fastapi, `package.json`→node+express/nest) e metadados de layout/deps. _(dono: T-SCAN)_
- **AC-004** — `ProjectConfig` persistido com `process_spec`, `merge_policy`, `battery_level` e regras por tipo (`ml`/`data_engineering` → `requires_product_design_review=false`). _(dono: T-CONFIG)_
- **AC-005** — `GET/PUT /projects/{id}/config` (owner/admin do projeto) leem/atualizam o config; member → `403`. _(dono: T-CONFIG)_
- **AC-006** — Re-scan manual é idempotente e atualiza o índice existente. _(dono: T-SCAN)_

## Notas técnicas

- **`app/projects/scanner.py`**: clona repo (ou lê path local), detecta linguagem
  via marcadores de arquivo, framework via conteúdo do manifest, lista arquivos
  chave (`README.md`, `ARCHITECTURE.md`, `docs/`, `.spec/`). `ScanResult` com
  `files`, `metadata`, `scanned_at`.
- **Modelos**: `ProjectConfig` (process_spec, merge_policy, battery_level, types
  JSON) e `ProjectKnowledgeIndex` (files, meta, scanned_at) — 1:1 com `Project`.
- **Repo de teste**: `/tmp/dp-target` (git local Python/pytest) criado para
  validar o scan; citado em `tests/conftest.py`.
- **Permissões**: scan/config exigem owner/admin do projeto; `member` → `403`.
- Estrutura C-S-R mantida: rotas em `app/api/routes/projects.py`, services em
  `app/services/project.py`, repos em `app/repositories/project.py`.

## Ajustes do deep review (F4)

- **Segurança do scanner (crítico)**: `repo_url` agora é validado — rejeita
  `ext::` (RCE), `file://`, valores iniciados com `-`, schemes fora de
  `https`/`ssh`, e paths locais fora do allowlist (`SCAN_ALLOWED_LOCAL_DIRS`,
  default `/tmp`). `git clone` usa `--` (evita option injection), timeout de 60s,
  `GIT_TERMINAL_PROMPT=0` e temp dir via `tempfile.mkdtemp`.
- **Info disclosure**: stderr do git não é mais devolvido ao cliente; erro
  genérico "falha ao clonar repo".
- **RBAC em GET config**: `get_project_config` agora exige owner/admin (antes
  qualquer member lia); member → `403` (PUT e GET).
- **`has_pytest`**: guard de `is_file()` antes de ler `pyproject.toml` (antes → 500
  em repos sem pyproject).
- **Session curta no scan**: `scan_repo` roda fora da session do DB (antes
  segurava conexão durante o clone).
- **Testes self-contained**: repo-alvo criado em fixture de sessão (não depende
  mais de `/tmp/dp-target` externo); adicionados testes de segurança (repo_url
  inseguro → 400), cross-company scan → 404, member scan/GET config → 403.

## Verificação

- `pytest tests/` → 27 testes passando (9 novos + 18 de S001/S002).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S003-project-onboarding` → todos os ACs PASS.

Próximas features: S004 (demandas + Celery), S005 (esteira LangGraph).