# F-052 — Self-host e real gate checks

## O que foi feito

Scripts de checklist de self-host e gate de credenciais reais, além da doc de
self-host.

Arquivos:
- `scripts/real_gate.py` — credenciais obrigatórias (F-058 operacional).
- `scripts/selfhost_check.py` — segredos/URLs/docs.
- `docs/self-host.md`.
- `tests/test_selfhost_gate.py`.

## Critérios de aceite

- **AC-001** — Real gate ausente/presente. Provado por `test_real_gate`.
- **AC-002** — Self-host check. Provado por `test_selfhost_check`.
- **AC-003** — Docs self-host. Provado por `test_selfhost_docs`.

## Validação

```bash
python -m pytest tests/test_selfhost_gate.py -q
python scripts/real_gate.py       # exit 1 até credenciais reais
python scripts/selfhost_check.py
```
