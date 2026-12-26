# F-043 — Evidence UI

## O que foi feito

Página Next.js para consultar eventos e evidence pack por run, com link a partir
do projeto, endpoints/tipos no client.

Arquivos:
- `frontend/app/(panel)/projetos/[id]/evidencias/page.tsx`.
- `frontend/lib/api/endpoints.ts` (`listEvents`, `getRunEvidence`).
- `frontend/lib/types.ts` (`EventOut`, `EvidencePack`).
- `frontend/app/(panel)/projetos/page.tsx` (link Evidências).
- `tests/test_evidence_ui.py`.

## Critérios de aceite

- **AC-001** — Consulta eventos/evidence. Provado por `test_page_fetches_data`.
- **AC-002** — Exibe status/artefatos/achados. Provado por `test_page_renders_sections`.
- **AC-003** — Endpoints/tipos e link. Provado por `test_endpoints_types_and_link`.

## Validação

```bash
python -m pytest tests/test_evidence_ui.py -q
cd frontend && npm run lint
```
