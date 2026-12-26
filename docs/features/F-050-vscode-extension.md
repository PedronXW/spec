# F-050 — VS Code extension (thin)

## O que foi feito

Extensão fina com comandos whoami/evidence chamando o CLI `dp`, token/base por
configuração.

Arquivos:
- `vscode-extension/package.json`.
- `vscode-extension/src/extension.ts`.
- `tests/test_vscode_extension.py`.

## Critérios de aceite

- **AC-001** — Comandos/engine declarados. Provado por `test_package_commands`.
- **AC-002** — Executa `dp` com `DP_TOKEN`. Provado por `test_extension_uses_cli`.
- **AC-003** — Evidence pede projeto/run. Provado por `test_evidence_prompts`.

## Validação

```bash
python -m pytest tests/test_vscode_extension.py -q
```
