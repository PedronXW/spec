# S012 — Preview environment

Feature que permite iniciar/encerrar um **ambiente de preview** do app para
revisão humana (produto/design), com URL + token por demanda. V1 usa um provider
local (URL simulada + token UUID), sem subir Docker real.

## Critérios de aceite implementados

- **AC-001** — `app/preview/`: `PreviewProvider` (ABC: `start`/`stop`) + `LocalPreviewProvider`. _(dono: T-PREVIEW)_
- **AC-002** — `POST /demands/{id}/preview/start` inicia o preview, gera token, persiste `preview {url, token, status}`. _(dono: T-API)_
- **AC-003** — URL do preview contém um token por demanda. _(dono: T-PREVIEW)_
- **AC-004** — `GET /demands/{id}` expõe `preview`. _(dono: T-API)_
- **AC-005** — `POST /demands/{id}/preview/stop` encerra (`stopped`). _(dono: T-API)_
- **AC-006** — Preview/start em demanda não-`pr_ready` → `409`. _(dono: T-API)_

## Notas técnicas

- **`app/preview/base.py`**: `PreviewProvider` (ABC).
- **`app/preview/local.py`**: `LocalPreviewProvider` — gera `local://preview/<demand>?token=<uuid>` e `status running`/`stopped`. Docker real fica para evolução.
- **`app/services/preview.py`**: `start_preview`/`stop_preview` com RBAC (member com acesso) e validação de status `pr_ready` (`PreviewNotAllowed` → 409).
- **Rotas**: adicionadas ao `app/api/routes/demands.py` (`preview/start`, `preview/stop`).
- **Modelo `Demand`**: coluna `preview` (JSON).

## Ajustes do deep review (F4)

- **Double start guard**: `start_preview` rejeita preview já rodando (`409`),
  não gera novo token/URL.
- **Testes de borda**: double start → 409, stop sem start → 409, cross-company
  preview → 404.

## Verificação

- `pytest tests/` → 85 testes passando (9 novos + 76 de S001–S011).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S012-preview-environment` → todos os ACs PASS.

Próximas features: S013 (review workflow + UI + merge configurável).