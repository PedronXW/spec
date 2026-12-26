# F-037 — Arquiteto: tool registry

## Histórias de usuário
- <U-001> **Como** Arquiteto, **quero** registrar ferramentas com manifesto, **para** o Neo executar ferramentas versionadas.
- <U-002> **Como** segurança, **quero** validar nome/versão e evitar duplicatas, **para** um registry confiável.

## Critérios de aceite
- AC-001 — [U-001] Registrar/listar/obter `ToolManifest` por nome.
- AC-002 — [U-002] Nome duplicado gera erro.
- AC-003 — [U-002] Versão fora de semver gera erro.

## Suposições
- A-001 — Registry em memória nesta spec; persistência depois. — confirmada
- A-002 — Semver `x.y.z`. — confirmada
- A-003 — Manifesto usa o contrato `ToolManifest`. — confirmada
