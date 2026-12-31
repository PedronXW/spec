# F-055 — Guardrails de arquitetura

## O que foi feito

### AC-001 — Detector estático por camada
`scripts/architecture_check.py` lê imports via AST e detecta:
- `app/api/routes/*`: DB/repositórios e SDK/adapter externo.
- `app/services/*`: sessão/ORM direto, FastAPI e SDK externo.
- `app/pipeline/nodes/*`: DB/repositórios e adapters/SDK externo.
- ORM (`app.db.models`) fora de `app/repositories`/`app/db`.

### AC-002 — Baseline da dívida atual
`.architecture-baseline.txt` congela as violações existentes. O repositório atual
passa no gate; novas violações e entradas obsoletas falham.

### AC-003 — Violação nova falha
Uma violação não registrada faz o script sair 1 e imprime `NEW`, arquivo e
import. Entradas que deixaram de existir imprimem `STALE` e também falham.

### AC-004 — Integração no quality gate
`scripts/quality.sh` executa `scripts/architecture_check.py` junto de ruff,
pytest e constituição.

### AC-005 — Documentação
Este documento cita todos os ACs implementados.

## Validação

```bash
python scripts/architecture_check.py
python -m pytest tests/test_architecture_guardrails.py -q
```
