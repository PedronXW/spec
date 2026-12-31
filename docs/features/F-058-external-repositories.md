# F-058 — Repositórios externos e services

## O que foi feito

### AC-001 — Repositórios externos
Novos adapters em `app/repositories/external/`:
- `git.py` (git/GitHub)
- `scanner.py` (clone/scan)
- `preview.py` (preview environment)
- `queue.py` (fila Celery)

### AC-002 — Services chamam repositórios
`services/project.py`, `review.py`, `preview.py` e `demand.py` passaram a usar
esses repositórios em vez de importar scanner/git/preview/fila diretamente.

### AC-003 — Baseline de arquitetura
Os services não importam mais `app.projects.scanner`, `app.runner.git_ops`,
`app.preview.local` nem `app.jobs.tasks`; o gate `architecture_check.py`
continua verde.

### AC-004 — Suíte verde
Projetos, review, preview, demandas e delivery continuam passando.

### AC-005 — Documentação
Este documento cita todos os ACs.

## Validação

```bash
python -m pytest tests/test_external_repositories.py tests/test_project_onboarding.py tests/test_review_workflow.py -q
python scripts/architecture_check.py
```
