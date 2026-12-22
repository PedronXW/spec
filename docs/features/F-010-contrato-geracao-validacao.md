# F-010 — Contrato de geração e validação

## AC-001 — target_files/kind
- `DemandCreate`, `Demand`, `DemandOut`, `PipelineState` e `PipelineService` carregam
  `target_files` (lista) e `kind` (`code/docs/infra`, default `code`).
- `DemandRepository.create` persiste os campos; `_demand_out` os expõe.
- Entrypoint executa migração idempotente (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`)
  no Postgres; SQLite/testes são no-op.

## AC-002 — Escopo e prompt
- `implement` filtra a saída para `target_files`; sem `target_files`, cai no fallback
  de caminhos citados na descrição.
- Duplicados por caminho mantêm a última versão.
- O prompt inclui `<tipo>` e `<arquivos-alvo>`.

## AC-003 — Retry focado
- Se algum `target_files` não aparecer na resposta, o `implement` faz **um** retry
  listando os faltantes e mescla o resultado (dedupe por caminho).
- Falha do retry não derruba a demanda; o verify decide.

## AC-004 — Validação estática
- `verify._validation_errors` valida:
  - Python via `compile`;
  - TOML via `tomllib`;
  - YAML via `yaml.safe_load`;
  - Dockerfile exige `FROM`.
- Erro bloqueia a demanda como `verified_failed` com detalhe do arquivo.

## AC-005 — Migração
- `DEMAND_COLUMNS_SQL` contém as colunas; `ensure_postgres_columns` só age no Postgres.
- Teste garante no-op em SQLite.

## Testes
- `tests/test_target_files.py`: API, escopo/dedupe, retry e path traversal.
- `tests/test_static_validation.py`: TOML/YAML/Dockerfile/Python.
- `tests/test_demand_migration.py`: SQL e no-op SQLite.

## Limitações
- O retry de **no-op** (arquivo idêntico ao repo) e chunking completo ficam na F-013;
  aqui o retry cobre arquivos-alvo faltantes.
- A validação não executa build/compose; isso é F-011.
- `target_files` é opcional para compatibilidade (fallback por descrição).
