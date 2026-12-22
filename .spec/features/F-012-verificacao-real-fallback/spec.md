# F-012 — Verificação real e fallback

## Histórias de usuário
- <U-001> **Como** mantenedor, **quero** que falha de instalação do alvo falhe a demanda, **para** não mascarar `pyproject`/deps quebrados.
- <U-002> **Como** mantenedor, **quero** rodar a suíte completa do repo, **para** pegar regressões fora dos testes novos.
- <U-003> **Como** mantenedor, **quero** proibir testes fallback (`assert True`) em código, **para** não mergear PR sem prova real.

## Critérios de aceite
- AC-001 — [U-001] o comando do sandbox instala o alvo sem `|| true`; falha de install → falha de verificação.
- AC-002 — [U-002] `verify` executa a suíte completa do repo (sem paths), antes de concluir; falha → todas as ACs falham.
- AC-003 — [U-003] testes marcados como fallback bloqueiam demandas `kind=code`; `docs/infra` continuam permitidos.
- AC-004 — [U-002] cada AC precisa de teste; AC sem teste falha mesmo com suíte verde.

## Suposições
- A-001 — A suíte completa usa o `pytest.ini`/testpaths do repo-alvo. — confirmada
- A-002 — Fallback é sinalizado em `state.tests["fallback"]` pelo `test_author`. — confirmada
- A-003 — Docker/venv continuam; instalação fatal vale para ambos. — confirmada

## Perguntas em aberto
- Nenhuma.
