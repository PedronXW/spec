# F-044 — Assist mode e tool factory

## Histórias de usuário
- <U-001> **Como** dev assistido, **quero** revisão + sugestão de ferramentas, **para** alinhar ao padrão da empresa.
- <U-002> **Como** Arquiteto, **quero** criar manifestos a partir de templates, **para** registrar ferramentas rapidamente.

## Critérios de aceite
- AC-001 — [U-001] `suggest_tools` sugere docs para .md e tests/review para .py.
- AC-002 — [U-001] `assist` retorna veredito do Smith + ferramentas sugeridas; vazio gera erro.
- AC-003 — [U-002] `build_manifest` cria ToolManifest de templates docs/tests e rejeita kind desconhecido.

## Suposições
- A-001 — Templates embutidos nesta spec. — confirmada
- A-002 — Revisão usa `review_artifacts` (determinístico+LLM opcional). — confirmada
- A-003 — Sem persistência de ferramentas ainda. — confirmada
