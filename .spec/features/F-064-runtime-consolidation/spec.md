# F-064 — Consolidação de runtime

## Contexto

Persistiam wrappers e adapters duplicados para scanner e preview.

## Histórias de usuário

- <U-001> **Como** mantenedor, **quero** adapters consolidados, **para** reduzir
  arquivos e camadas equivalentes.
- <U-002> **Como** time, **quero** testes de preview/scanner no mesmo módulo,
  **para** facilitar manutenção.

## Critérios de aceite

- AC-001 — [U-001] `RepoScannerRepository` vive junto de `scan_repo` em
  `repositories/external/repo_scanner.py`; `external/scanner.py` deixa de existir.
- AC-002 — [U-001] `PreviewProvider`, `LocalPreviewProvider` e `PreviewRepository`
  vivem em `repositories/external/preview.py`; `preview_base.py` e
  `preview_local.py` deixam de existir.
- AC-003 — [U-002] Imports e suíte continuam funcionando; baseline regenerado.
- AC-004 — [U-002] `docs/features/F-064-runtime-consolidation.md` cita os ACs.

## Suposições

- A-001 — Sandbox/git permanecem como estão nesta rodada. — confirmada
- A-002 — Contratos públicos não mudam. — confirmada
