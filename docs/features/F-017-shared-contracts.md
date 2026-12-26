# F-017 — Contratos compartilhados v1

## O que foi feito

Criamos o pacote `app/contracts` com os 9 contratos estritos compartilhados pela
plataforma, versão única e geração de JSON Schema.

Arquivos:
- `app/contracts/models.py` — modelos Pydantic v2 (`extra="forbid"`).
- `app/contracts/__init__.py` — superfície pública e `CONTRACT_VERSION`.
- `tests/contracts/test_contracts.py` — export, validação estrita, round-trip e schema.

## Critérios de aceite

- **AC-001** — `app.contracts` exporta `Event`, `Finding`, `ReviewVerdict`,
  `EvidencePack`, `ExpectationPack`, `PlanDAG`, `ToolManifest`, `CorrectionList`,
  `AssemblyVerdict` e `CONTRACT_VERSION` semver. Provado por `test_exports`.
- **AC-002** — Todo contrato rejeita campo obrigatório ausente e campo extra.
  Provado por `test_strict_validation`.
- **AC-003** — Instâncias representativas sobrevivem a round-trip JSON preservando
  valores. Provado por `test_roundtrip`.
- **AC-004** — JSON Schema determinístico e com `properties` para todos os
  contratos. Provado por `test_json_schema`.

## Validação

```bash
python -m pytest tests/contracts/test_contracts.py -q
ruff check app/contracts tests/contracts
```

## Limitações / próximos passos

Persistência append-only, replay e evidence pack real entram na F-018
(Merovingian). A F-018 pode adicionar campos ao `Event` apenas com bump de
`CONTRACT_VERSION` e testes de compatibilidade.
