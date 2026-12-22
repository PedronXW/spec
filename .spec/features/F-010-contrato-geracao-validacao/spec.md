# F-010 — Contrato de geração e validação

## Histórias de usuário
- <U-001> **Como** engenheiro da plataforma, **quero** que cada demanda declare os arquivos-alvo, **para** que o `implement` não devolva o repo inteiro nem caminhos errados.
- <U-002> **Como** mantenedor, **quero** validar sintaxe e formato antes do PR, **para** impedir TOML/YAML/Dockerfile/Python inválidos.
- <U-003> **Como** operador, **quero** retry quando arquivos-alvo faltarem, **para** recuperar geração parcial sem intervenção manual.

## Critérios de aceite
- AC-001 — [U-001] `target_files` e `kind` existem em `DemandCreate`, `Demand`, `DemandOut`, `PipelineState` e `PipelineService`, com migração idempotente no Postgres.
- AC-002 — [U-001] `implement` filtra a saída para `target_files`, remove duplicados e inclui os arquivos-alvo no prompt.
- AC-003 — [U-003] quando faltar algum `target_files`, o `implement` faz **um retry focado** listando os faltantes e mescla o resultado.
- AC-004 — [U-002] `verify` valida Python (`compile`), TOML (`tomllib`), YAML (`yaml.safe_load`) e Dockerfile (`FROM`), falhando com detalhe.
- AC-005 — [U-002] a migração de colunas (`target_files`, `kind`) é idempotente e não afeta SQLite/testes.

## Suposições
- A-001 — `target_files` vazio mantém compatibilidade (fallback para caminhos citados na descrição). — confirmada
- A-002 — `kind` aceita `code/docs/infra`; default `code`. — confirmada
- A-003 — O retry focado é no máximo 1 vez por demanda. — confirmada
- A-004 — PyYAML é dependência de runtime para validação de YAML. — confirmada

## Perguntas em aberto
- Nenhuma.
