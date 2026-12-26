# F-025 — CI/CD quality gates

## Histórias de usuário
- <U-001> **Como** mantenedor, **quero** CI rodando lint/testes/constituição em todo PR, **para** bloquear regressões.
- <U-002> **Como** desenvolvedor, **quero** um comando único de qualidade, **para** reproduzir o CI localmente.

## Critérios de aceite
- AC-001 — [U-001] Workflow GitHub Actions roda em push/PR e chama `scripts/quality.sh`.
- AC-002 — [U-002] `scripts/quality.sh` roda ruff, pytest e todos os scans da constituição.
- AC-003 — [U-001] Workflow usa Python 3.12 e instala as dependências do projeto.
- AC-004 — [U-002] Teste valida o contrato do workflow/script (conteúdo e sintaxe).

## Suposições
- A-001 — CI usa GitHub Actions com Python 3.12. — confirmada
- A-002 — Instalação via `pip install -e .` (hatchling packages app). — confirmada
- A-003 — Scans da constituição executados por `scripts/constitution/checks.py` e `check_rules.py`. — confirmada
- A-004 — Sem segredos no workflow; providers reais ficam para F-058. — confirmada
