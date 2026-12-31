# F-062 — Remoção de wrappers e duplicatas

## O que foi feito

### AC-001 — Arquivos removidos
`repositories/company.py`, `pipeline/persistence.py`, `domain/errors.py` e
`api/routes/errors.py` foram removidos.

### AC-002 — Persistência e ScanError únicos
Nodes usam `pipeline_data.update_status` diretamente; `ScanError` agora vive em
`services/errors.py`.

### AC-003 — Rotas sem helper de RBAC
As rotas não usam mais `raise_rbac_error`; `NotFound`/`PermissionDenied` são
tratados pelos handlers globais.

### AC-004 — Dependências
`typer` e `alembic` foram removidos do `pyproject.toml` por não terem uso.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_remove_wrappers.py -q
python -m pytest -q
```
