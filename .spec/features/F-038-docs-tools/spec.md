# F-038 — Ferramentas de documentação

## Histórias de usuário
- <U-001> **Como** Arquiteto, **quero** gerar e validar documentação por seções, **para** padronizar docs por projeto.
- <U-002> **Como** operador, **quero** detectar seções faltantes, **para** bloquear docs incompletos.

## Critérios de aceite
- AC-001 — [U-001] `generate_docs` gera Markdown determinístico (título + seções em ordem).
- AC-002 — [U-002] `validate_docs` retorna seções faltantes (case-insensitive).
- AC-003 — [U-002] Título vazio gera `DocsError`; conteúdo vazio marca todas as seções.

## Suposições
- A-001 — Seções são strings; ordem do dict é preservada. — confirmada
- A-002 — Cabeçalho `## <seção>` é o formato canônico. — confirmada
- A-003 — Sem LLM; determinístico. — confirmada
