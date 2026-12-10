# F2 — Criação de repositório GitHub + projetos privados

Feature que permite criar o repositório **direto na plataforma** ao registrar um
projeto (sem sair do painel), com os repositórios **privados por padrão**, e
configurar a visibilidade/nome/descrição no `ProjectConfig`.

## Critérios de aceite implementados

- **AC-001** — `POST /projects` com `create_repo` cria o repositório no GitHub (via `GitHubGitProvider.create_repository`) e usa a URL resultante como `repo_url`. _(dono: T-CREATE)_
- **AC-002** — Repositório criado privado por default (`private=true` quando não informado; `github_repos_private` no Settings). _(dono: T-CREATE)_
- **AC-003** — `GET/PUT /projects/{id}/config` expõe/atualiza `repo_private`, `repo_name`, `repo_description`. _(dono: T-CONFIG)_
- **AC-004** — Criar repo sem token do GitHub (ou provider `local`) → `400` com mensagem clara. _(dono: T-CREATE)_
- **AC-005** — A tela de criação de projeto oferece "Criar novo repositório (privado)" com nome/descrição; ao usar, não exige `repo_url`. _(dono: T-FRONT)_

## Notas técnicas

- **`app/runner/git_ops.py`**: `GitProvider.create_repository` (default) +
  `GitHubGitProvider.create_repository` (usa `POST /user/repos` via PyGithub,
  `private` por default) + `github_username()`.
- **`app/config/settings.py`**: novo `github_repos_private` (default `True`).
- **`app/services/project.py`**: `create_project` aceita `create_repo`
  (`RepoCreationError` → 400 quando não há token/provider local); `_config_out`
  centraliza a serialização com `repo_private/repo_name/repo_description`.
- **Schemas**: `CreateRepoRequest`; `ProjectCreate.repo_url` opcional +
  `create_repo`; `ProjectConfigOut/Update` com os campos de repo.
- **Frontend**: modal "Novo projeto" com checkbox "Criar novo repositório
  (privado)" e campos nome/descrição (sem exigir `repo_url`).
- **Testes**: 104 passando (5 novos + 99 existentes), ruff e mypy limpos.

## Ajustes do deep review (F4)

- **Privacidade forçada (security)**: com `github_repos_private=True`, o valor
  `private=false` enviado pelo cliente é **ignorado** — o repositório é sempre
  privado; a config reflete a visibilidade efetiva.
- **Validação do nome do repo (security)**: regex `^[a-zA-Z0-9._-]+$` + rejeição
  de `.`/`..`/sufixo `.git` no schema (`CreateRepoRequest`).
- **Erros do GitHub → 400 (security)**: `GithubException` e afins são capturados
  e convertidos em `RepoCreationError` (400) com mensagem sanitizada (sem vazar
  a resposta da API/stack).
- **Pendências (hardening)**: rate-limit/quota por company na criação de repos;
  criar repo após a transação DB (evitar repos órfãos em falha de insert).

## Verificação

- `pytest tests/` → 105 testes passando (6 novos + 99 existentes).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `npm run lint` + `npm run build` (frontend) → limpos.
- `specs proof --strict F2-github-repo-creation` → todos os ACs PASS.