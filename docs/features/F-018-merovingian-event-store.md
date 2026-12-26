# F-018 — Merovingian event store

## O que foi feito

Implementamos o event store append-only com idempotência, filtros, replay e
evidence pack, além da API autenticada.

Arquivos:
- `app/db/models.py` — `EventRecord` (seq autoincrement, tenant/projeto, idempotência).
- `app/events/service.py` — append/list/replay/evidence.
- `app/api/routes/events.py` — POST `/events`, GET eventos por projeto, GET evidence por run.
- `app/api/schemas/__init__.py` — `EventCreate`, `EventOut`.
- `tests/events/test_merovingian.py` e `tests/events/test_events_api.py`.
- `scripts/constitution/checks.py` — C-EVID-001 agora exige o event store.

## Critérios de aceite

- **AC-001** — Append persiste com tenant/projeto/run e `seq` crescente. Provado por `test_append_persists_ordered`.
- **AC-002** — `idempotency_key` evita duplicata. Provado por `test_idempotency_key_dedupes`.
- **AC-003** — Listagem filtra por run/correlação e isola tenant. Provado por `test_list_filters_and_tenant_isolation`.
- **AC-004** — Replay ordenado e `EvidencePack` agrega eventos/artefatos/veredito/hashes. Provado por `test_replay_and_evidence_pack`.
- **AC-005** — API autenticada e cross-tenant negado. Provado por `test_api_events_flow`.

## Validação

```bash
python -m pytest tests/events -q
ruff check app tests/events
python scripts/constitution/checks.py evidence
```

## Limitações / próximos passos

A CLI de eventos fica para F-032. A F-019/F-020 migram `company_id` para
Organization/Workspace; o event store acompanhará o novo escopo de tenant.
