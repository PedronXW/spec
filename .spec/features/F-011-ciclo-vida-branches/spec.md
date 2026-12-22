# F-011 — Ciclo de vida de branches

## Histórias de usuário
- <U-001> **Como** mantenedor, **quero** que a branch da demanda seja apagada após merge, **para** não acumular lixo.
- <U-002> **Como** revisor, **quero** que rejeitar/fechar também apague a branch, **para** não deixar órfãs.
- <U-003> **Como** operador, **quero** limpeza de órfãs com dry-run e proteção do legado, **para** manter o repo limpo sem apagar histórico antigo.

## Critérios de aceite
- AC-001 — [U-001] `create_repository` ativa `delete_branch_on_merge=True` no GitHub.
- AC-002 — [U-001] `merge_pull_request` apaga a branch head após o merge (idempotente; 404 ignorado).
- AC-003 — [U-002] rejeição fecha o PR e apaga a branch; `close_pull_request` faz isso.
- AC-004 — [U-003] `cleanup_branches(keep, dry_run)` apaga branches sem PR aberto, exceto `keep`/default; retorna relatório.
- AC-005 — [U-002] provider local apaga a branch `demand/<id>` no cleanup.

## Suposições
- A-001 — O token tem permissão de admin no repo para `edit`/deletar refs. — confirmada
- A-002 — Deletar branch é idempotente; 404 é ignorado. — confirmada
- A-003 — Rejeitar = fechar PR + apagar branch; retry parte da main. — confirmada
- A-004 — As 48 branches legadas não são tocadas; cleanup recebe `keep`/é executado só no v2. — confirmada

## Perguntas em aberto
- Nenhuma.
