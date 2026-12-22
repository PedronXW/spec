# F-008 — Pipeline correctness P0

## Histórias de usuário
- <U-001> **Como** engenheiro da plataforma, **quero** que o pipeline leia o código existente do repo-alvo e teste em ambiente isolado, **para** que demandas incrementais componham sobre o código real e as dependências do projeto.
- <U-002> **Como** engenheiro da plataforma, **quero** que configurações de projeto, review e auth sejam respeitadas, **para** operar com endpoints GitHub alternativos e modelos por tipo de revisão.
- <U-003> **Como** mantenedor, **quero** a mudança documentada e revisada, **para** manter o fluxo spec-anchored auditável.

## Critérios de aceite
- AC-001 — [U-001] `implement` inclui um contexto limitado do repo (árvore + trechos de código) no prompt e segue sem contexto se o clone falhar.
- AC-002 — [U-001] `verify` executa pytest numa venv isolada; instala o projeto-alvo apenas quando `VERIFY_INSTALL_TARGET=true`; se a preparação falhar, usa o interpretador atual e registra o fallback.
- AC-003 — [U-002] O provider GitHub usa `GITHUB_API_URL` como base do cliente.
- AC-004 — [U-002] `POST /auth/refresh` renova tokens com refresh token válido; access token, inválido ou expirado → 401.
- AC-005 — [U-002] A review battery usa `model`/`temperature` do ReviewType quando definidos, com fallback para o global.

## Suposições
- A-001 — O contexto do repo é limitado por `max_files`/`max_chars` e ignora `.git` e binários. — confirmada
- A-002 — A venv usa `python -m venv --system-site-packages` + `pip install`; falha cai no interpretador atual. — confirmada
- A-003 — `model`/`temperature` do ReviewType sobrescrevem o global apenas quando não nulos. — confirmada
- A-004 — O refresh token já é emitido; o endpoint valida `type=refresh`. — confirmada
- A-005 — `GITHUB_API_URL` default é `https://api.github.com`. — confirmada

## Perguntas em aberto
- Nenhuma.
