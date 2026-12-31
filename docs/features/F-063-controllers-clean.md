# F-063 — Controllers e erros sem ruído

## O que foi feito

### AC-001 — `try/except` redundante removido
Rotas não capturam mais `PermissionDenied`/`NotFound` apenas para relançar.

### AC-002 — Exceções de negócio preservadas
`CompanyRuleError`, `DependencyBlocked`, `SpecApprovalError`, `PreviewNotAllowed`,
`ReviewStateError`, `ScanError`, `RepoCreationError`, `InvalidCapabilitiesError`
e `InvalidReviewSlugsError` continuam mapeadas na rota.

### AC-003 — Handlers globais
`NotFound`/`PermissionDenied` continuam retornando 404/403 via handlers em
`app/main.py`.

### AC-004 — Suíte
Auth, projects, demands, review, preview e company continuam verdes.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_controllers_clean.py tests/test_project_onboarding.py -q
python -m pytest -q
```
