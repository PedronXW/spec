# F-025 — CI/CD quality gates

## O que foi feito

Adicionamos o pipeline de CI e um comando único de qualidade local que roda
lint, testes e todos os scans da constituição.

Arquivos:
- `.github/workflows/ci.yml` — push/PR, Python 3.12, install + quality.
- `scripts/quality.sh` — ruff, pytest e scans da constituição.
- `tests/test_ci_quality.py` — contrato do workflow/script.

## Critérios de aceite

- **AC-001** — Workflow em push/PR chama `scripts/quality.sh`. Provado por `test_workflow_contract`.
- **AC-002** — `quality.sh` roda ruff, pytest e todos os scans. Provado por `test_quality_script_contract` e execução real.
- **AC-003** — Workflow usa Python 3.12 e instala dependências. Provado por `test_workflow_contract`.
- **AC-004** — Teste valida conteúdo e sintaxe do script. Provado por `test_ci_quality.py`.

## Validação

```bash
PYTHON=.venv/bin/python bash scripts/quality.sh   # exit 0
python -m pytest tests/test_ci_quality.py -q
```

## Limitações / próximos passos

CI usa GitHub Actions; integrações reais (GitHub App/Stripe/providers) ficam para
as fases seguintes. Sem segredos no workflow.
