# F-064 — Consolidação de runtime

## O que foi feito

### AC-001 — Scanner
`RepoScannerRepository` foi incorporado em
`repositories/external/repo_scanner.py`; `external/scanner.py` foi removido.

### AC-002 — Preview
`PreviewProvider`, `LocalPreviewProvider` e `PreviewRepository` agora vivem em
`repositories/external/preview.py`; `preview_base.py` e `preview_local.py` foram
removidos.

### AC-003 — Imports/suíte/baseline
Imports atualizados, suíte completa verde e baseline regenerado.

### AC-004 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_runtime_consolidation.py tests/test_preview_environment.py -q
python scripts/architecture_check.py
```
