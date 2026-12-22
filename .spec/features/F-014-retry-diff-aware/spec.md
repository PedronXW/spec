# F-014 — Retry diff-aware

## Histórias de usuário
- <U-001> **Como** mantenedor, **quero** que o `implement` detecte saída idêntica ao repo e tente de novo, **para** não gerar PR vazio.

## Critérios de aceite
- AC-001 — [U-001] `load_repo_files(repo_url)` retorna mapa caminho→conteúdo para repo local permitido; vazio em URL inválida/falha de clone.
- AC-002 — [U-001] se todos os arquivos gerados forem idênticos ao repo, o `implement` faz um retry com feedback e usa o novo resultado.
- AC-003 — [U-001] se ao menos um arquivo mudou, não há retry; retry não roda sem LLM.

## Suposições
- A-001 — Comparação textual exata; no máximo 1 retry. — confirmada
- A-002 — `load_repo_files` usa validação/allowlist do contexto. — confirmada
- A-003 — PR sem mudança continua bloqueado no provider. — confirmada

## Perguntas em aberto
- Nenhuma.
