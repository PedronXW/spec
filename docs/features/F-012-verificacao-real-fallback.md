# F-012 — Verificação real e fallback

## AC-001 — Instalação fatal
- `_pytest_command` instala `pytest` e o alvo (`pip install .`) **sem `|| true`**.
- Falha de instalação encerra o comando; o verify retorna falha (não mascara pyproject/deps).

## AC-002 — Suíte completa
- `verify` roda `pytest` sem paths (testpaths do repo-alvo) após aplicar implementação/testes.
- Se a suíte completa falhar, **todas as ACs** falham com `suíte completa falhou: ...`.
- A suíte inclui os testes antigos do repo + os novos (regressão real).

## AC-003 — Fallback proibido em código
- `test_author` marca `state.tests["fallback"]=True` quando usa testes determinísticos.
- `verify` bloqueia `kind=code` com fallback.
- `docs/infra` continuam permitindo fallback.

## AC-004 — AC sem teste
- Mesmo com suíte verde, cada AC precisa de um teste associado; AC sem teste falha.
- AC com `ac_id` desconhecido também falha.

## Testes
- `tests/test_verify_suite.py`: install fatal, suíte completa, fallback code/docs, AC sem teste.
- `tests/test_test_author_fallback.py`: flag `fallback` verdadeira/falsa.
- Testes antigos ajustados ao novo contrato (suíte completa/fallback).

## Limitações
- Serviços reais (Postgres/pgvector/Redis) e build/smoke do alvo ficam para a próxima
  spec (verificação com serviços).
- O fallback é permitido apenas para docs/infra; demandas de código que dependem do
  fallback falham por design.
