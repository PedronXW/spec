# F-015 — Chunking e requires product/design

## AC-001 — Chunking por arquivo
- `implement`, após a primeira geração, calcula os `target_files` faltantes e faz
  **um prompt focado por arquivo** ("Retorne SOMENTE esse arquivo"), mesclando o resultado.
- Um arquivo faltante = um retry; três faltantes = três retries focados.
- O retry diff-aware (F-014) continua depois.

## AC-002 — Seed 8 bases
- `_BASE_REVIEWS` inclui `product` e `design`; o seed agora cria 8 tipos.
- Idempotente; empresas existentes recebem os novos ao rodar o seed novamente.

## AC-003 — requires_product_design_review
- `_selected_review_types` lê `knowledge.rules`; se `kind=code` e a regra é true,
  adiciona `product` e `design` habilitados ao conjunto (mesmo com seleção explícita).

## AC-004 — Disabled
- product/design desabilitados/ausentes são ignorados.

## Testes
- `tests/test_chunking_requires.py`: chunking 3 arquivos, requires on/off/disabled.
- `tests/test_review_type_seed.py` e `tests/test_project_reviews.py` ajustados ao seed 8
  e à regra; os testes de seleção explícita usam `types.requires=false`.

## Limitações
- Chunking é por arquivo faltante; não divide um arquivo grande em pedaços.
- Empresas antigas precisam rodar `/review-types/seed` de novo para ganhar product/design.
