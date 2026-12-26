# F-030 — Neo executor de artefatos

## Histórias de usuário
- <U-001> **Como** executor, **quero** aplicar artefatos em uma árvore de trabalho, **para** materializar o que o plano definiu.
- <U-002> **Como** segurança, **quero** impedir path traversal e conflitos divergentes, **para** não escrever fora do sandbox.

## Critérios de aceite
- AC-001 — [U-001] `apply_artifacts` escreve arquivos sob a raiz e retorna os caminhos aplicados.
- AC-002 — [U-002] Caminhos absolutos ou com `..` são rejeitados.
- AC-003 — [U-002] Caminhos duplicados com conteúdo divergente geram `NeoError`; idênticos são permitidos.

## Suposições
- A-001 — Neo v1 é aplicador de arquivos; sandbox/exec ficam no verify existente. — confirmada
- A-002 — Caminhos são relativos POSIX. — confirmada
- A-003 — Conteúdo é texto. — confirmada
