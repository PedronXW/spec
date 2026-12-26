# F-042 — Delivery API wiring

## O que foi feito

Endpoint de entrega que roda Oracle→Morpheus→Smith→Neo em diretório temporário,
registra eventos no Merovingian e expõe evidence por run.

Arquivos:
- `app/api/routes/deliveries.py` — `POST /projects/{id}/deliveries`.
- `app/api/schemas/__init__.py` — DeliveryRequest/Response.
- `tests/test_delivery_api.py`.

## Critérios de aceite

- **AC-001** — Entrega limpa approved e aplica. Provado por `test_clean_delivery`.
- **AC-002** — Inválida changes_required sem aplicar. Provado por `test_blocked_delivery`.
- **AC-003** — Eventos e evidence por run. Provado por `test_clean_delivery`.
- **AC-004** — Cross-tenant negado. Provado por `test_cross_tenant_denied`.

## Validação

```bash
python -m pytest tests/test_delivery_api.py -q
python -m pytest -q
ruff check app tests
```
