# F-050 — VS Code extension (thin)

## Histórias de usuário
- <U-001> **Como** dev, **quero** comandos no VS Code, **para** consultar identidade e evidência sem sair do editor.
- <U-002> **Como** segurança, **quero** usar token configurado no editor, **para** autenticar no CLI.

## Critérios de aceite
- AC-001 — [U-001] `package.json` declara comandos whoami/evidence e engine.
- AC-002 — [U-001] Extensão registra comandos via `dp` (execFile) com `DP_TOKEN`.
- AC-003 — [U-001] Comando de evidência pede projeto/run.

## Suposições
- A-001 — Extensão fina que chama o CLI `dp`. — confirmada
- A-002 — Token vem de configuração `demandPipeline.token`. — confirmada
- A-003 — Build/deps do VS Code ficam fora do CI desta spec. — confirmada
