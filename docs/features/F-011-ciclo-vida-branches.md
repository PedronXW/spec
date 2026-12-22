# F-011 — Ciclo de vida de branches

## AC-001 — Auto-delete no repo
- `GitHubGitProvider.create_repository` chama `repo.edit(delete_branch_on_merge=True)`.
- O merge da PR (manual/UI) passa a apagar a head branch no GitHub.

## AC-002 — Pós-merge
- `merge_pull_request` só apaga a branch **se o merge aconteceu** (`status.merged`).
- `_delete_ref` é idempotente: 404/já apagada → `False`.
- Retorno inclui `branch_deleted`.

## AC-003 — Rejeição/fechamento
- `reject_review` chama `_close_pr`, que usa `close_pull_request`:
  - fecha o PR (`state=closed`);
  - apaga a branch head.
- Provider local: `close_pull_request` é no-op; `delete_branch` remove a branch local.

## AC-004 — Limpeza de órfãs
- `cleanup_branches(repo_url, keep, dry_run)`:
  - preserva a default, `keep` e branches com PR aberto;
  - apaga as demais (merged/closed/sem PR);
  - `dry_run` retorna o relatório sem apagar.
- As 48 branches legadas não são tocadas; o caller passa `keep`/não roda no legado.

## AC-005 — Provider local
- `LocalGitProvider.delete_branch` faz checkout da default se necessário e `git branch -D`.
- `cleanup_branches` local opera por lista de branches e `keep`.

## Limitações
- O agendamento periódico do `cleanup_branches` (Celery beat) e o endpoint de
  manutenção ficam como follow-up; o caminho normal (merge/rejeição) já apaga.
- Fechamentos manuais fora do app dependem do auto-delete do GitHub ou de rodar o
  cleanup com `keep` adequado.
- O legado (branches antigas) permanece por decisão de escopo.
