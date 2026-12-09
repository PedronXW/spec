# S009 — GitHub PR + git_ops

Feature que adiciona o nó `pr` à esteira: após `verify` bem-sucedido, abre um
PR no GitHub (branch própria, commit da implementação + testes, descrição com o
que/porquê) e persiste `pr {branch, url}` na demanda.

## Critérios de aceite implementados

- **AC-001** — `app/runner/git_ops.py`: `GitProvider` (ABC) + `LocalGitProvider` + `GitHubGitProvider` (PyGithub) + factory `get_git_provider`. _(dono: T-GITOPS)_
- **AC-002** — Nó `pr` cria branch/commit e abre PR via provider; persiste `pr {branch, url}`. _(dono: T-PR)_
- **AC-003** — Demanda avança para `pr_ready` com `pr.url`/`pr.branch`; `status_history` registra. _(dono: T-PR)_
- **AC-004** — Descrição do PR contém título, ACs e plano. _(dono: T-PR)_
- **AC-005** — Se `verify` falhou (`verified_failed`), o nó `pr` não abre PR (fica `verified_failed`). _(dono: T-PR)_

## Notas técnicas

- **`app/runner/git_ops.py`**: `LocalGitProvider` opera num repo git local real
  (checkout branch, escreve arquivos, commit, retorna `local://<branch>`);
  `GitHubGitProvider` usa PyGithub (branch, update_file, create_pull). Factory
  conforme `settings.github_provider` (`local`|`github`).
- **Nó `pr`**: monta `files` = implementation + tests, gera body (título, ACs,
  plano), busca `repo_url` do projeto, chama provider. Só roda se
  `status == verified` (rota condicional no grafo).
- **Grafo**: `verify → (verified → pr → END | verified_failed → END)`.
- **Modelo `Demand`**: coluna `pr` (JSON).
- **Compatibilidade**: pipeline agora termina em `pr_ready`; testes de
  S004/S005/S008 atualizados para `verified` como transição.

## Ajustes do deep review (F4)

- **Segurança (path traversal, high)**: `LocalGitProvider` agora resolve e valida
  caminhos — rejeita absolutos e `..` que escapam do repo.
- **GitHubGitProvider (high)**: trata arquivos novos via `create_file` (antes
  `get_contents` falhava com 404 em arquivo novo); branch reutilizada se já
  existir.
- **Branch default**: `LocalGitProvider` detecta a branch base atual (não
  hardcode `main`).
- **Error handling**: nó `pr` captura falha do provider → `pr_failed` (antes
  crashava o pipeline).
- **`DemandStatus.pr_failed`** adicionado.

## Verificação

- `pytest tests/` → 65 testes passando (5 novos + 60 de S001–S008).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S009-github-pr-git-ops` → todos os ACs PASS.

Próximas features: S010 (ReviewType + seed), S011 (review_battery).