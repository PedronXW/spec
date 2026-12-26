# F-024 — Capability flags por projeto

## Histórias de usuário
- <U-001> **Como** dono do projeto, **quero** habilitar/desabilitar capacidades, **para** controlar o que a plataforma pode fazer naquele projeto.
- <U-002> **Como** segurança, **quero** defaults seguros e validação, **para** evitar flags inválidas.

## Critérios de aceite
- AC-001 — [U-001] Todo projeto expõe `capabilities` com defaults (autonomous, assist, assembly, architect_tools, audit_export).
- AC-002 — [U-001] Atualizar capabilities persiste por projeto; chave desconhecida ou valor não-booleano é rejeitado.
- AC-003 — [U-002] Helper `capability_enabled(config, name)` aplica override ou default e é usado na saída da config.

## Suposições
- A-001 — Defaults: autonomous/assist/assembly/architect_tools=true; audit_export=false. — confirmada
- A-002 — Allowlist fixa de chaves; valores booleanos. — confirmada
- A-003 — Armazenamento JSON no ProjectConfig; merge com defaults na saída. — confirmada
