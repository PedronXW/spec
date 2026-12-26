# F-032 — GitHub App integration

## Histórias de usuário
- <U-001> **Como** GitHub, **quero** webhooks assinados, **para** acionar a revisão com segurança.
- <U-002> **Como** dev, **quero** check run com o veredito do Smith, **para** ver o resultado no PR.

## Critérios de aceite
- AC-001 — [U-001] Verificação HMAC SHA-256 de assinatura válida/inválida (constant-time).
- AC-002 — [U-001] Parse de `pull_request` (repo/sha/número/installation) para ações relevantes; ignora fechado.
- AC-003 — [U-002] `GitHubAppClient.create_check_run` obtém token de instalação e posta check run correto.
- AC-004 — [U-001] Evento inválido/sem campos gera erro claro.

## Suposições
- A-001 — Credenciais reais entram depois (F-058); testes usam HMAC local e httpx mock. — confirmada
- A-002 — Ações relevantes: opened/synchronize/reopened. — confirmada
- A-003 — API GitHub REST `check-runs` com Bearer token. — confirmada
