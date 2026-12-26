# F-017 — Contratos compartilhados v1

## Histórias de usuário
- <U-001> **Como** desenvolvedor da plataforma, **quero** contratos tipados compartilhados, **para** que módulos troquem dados validados e consistentes.
- <U-002> **Como** agente do fluxo /spec, **quero** contratos versionados e com JSON Schema, **para** detectar drift entre spec, eventos e artefatos.
- <U-003> **Como** mantenedor, **quero** validação estrita (campos obrigatórios e extras proibidos), **para** falhar cedo em dados inválidos.

## Critérios de aceite
- AC-001 — [U-001] `app.contracts` exporta os 9 contratos (`Event`, `Finding`, `ReviewVerdict`, `EvidencePack`, `ExpectationPack`, `PlanDAG`, `ToolManifest`, `CorrectionList`, `AssemblyVerdict`) e `CONTRACT_VERSION` semver.
- AC-002 — [U-003] Todo contrato rejeita campo obrigatório ausente e campo desconhecido (extra proibido).
- AC-003 — [U-001] Instâncias representativas sobrevivem a round-trip JSON (`model_dump_json` → `model_validate_json`) preservando valores.
- AC-004 — [U-002] A geração de JSON Schema funciona e é determinística para todos os contratos.

## Suposições
- A-001 — Pydantic v2 está disponível no projeto. — confirmada
- A-002 — Contratos v1 usam `extra="forbid"`. — confirmada
- A-003 — Versão única `CONTRACT_VERSION = "1.0.0"`, sem campo de versão por modelo. — confirmada
- A-004 — Persistência/event store ficam na F-018; esta spec é só contratos. — confirmada

## Perguntas em aberto
- Nenhuma.
