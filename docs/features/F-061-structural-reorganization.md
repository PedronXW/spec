# F-061 — Reorganização estrutural do app

## O que foi feito

### AC-001 — Árvore enxuta
`app/` passou a ter 8 subdiretórios de primeira camada: `api`, `cli`, `db`,
`domain`, `jobs`, `pipeline`, `repositories`, `services`.

### AC-002 — Pacotes antigos removidos
Saíram `auth`, `tokens`, `events`, `scim`, `projects`, `runner`, `integrations`,
`llm`, `roles`, `preview`, `contracts`, `config`.

### AC-003 — Novos locais
- settings → `app/config.py`
- contratos → `app/domain/contracts.py`
- adapters externos → `app/repositories/external/`
- agentes de delivery → `app/services/delivery_agents/`
- store de eventos/tokens/scim → `app/services/`
- checkpointer → `app/db/checkpoint.py`

### AC-004 — Baseline
`.architecture-baseline.txt` regenerado para a nova árvore.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_structural_reorganization.py -q
python scripts/architecture_check.py
python -m pytest -q
```
