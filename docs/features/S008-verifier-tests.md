# S008 — Verifier (testes por AC)

Feature que adiciona os nós `test_author` e `verify` à esteira: gera testes
cobrindo cada AC e valida cobertura + sanidade (compile), avançando a demanda
para `verified` (ou `verified_failed` se algum AC ficar sem teste/falhar).

## Critérios de aceite implementados

- **AC-001** — Nó `test_author` gera testes (TestFile[] com `ac_id`) por AC, persistidos em `tests`. _(dono: T-TESTS)_
- **AC-002** — Nó `verify` valida AC↔teste e sanidade (compile), gerando `test_results` por AC. _(dono: T-VERIFY)_
- **AC-003** — AC sem teste → `verified_failed` (não avança para `verified`). _(dono: T-VERIFY)_
- **AC-004** — Demanda avança para `verified` com `test_results`; `status_history` registra. _(dono: T-VERIFY)_

## Notas técnicas

- **`app/pipeline/nodes/test_author.py`**: LLM estruturado `Tests` (lista de
  `TestFile` com `ac_id`); fallback gera um teste genérico por AC.
- **`app/pipeline/nodes/verify.py`**: `_build_results` — para cada arquivo de
  teste: AC desconhecido → fail; conteúdo não compila → fail; cobertura
  ausente (AC sem teste) → fail; tudo ok → `verified`.
- **`DemandStatus.verified_failed`** adicionado (não-terminal).
- **Grafo**: `classify → knowledge → analyze → implement → test_author → verify → END`.
- **Modelo `Demand`**: colunas `tests` (JSON) e `test_results` (JSON).
- **Compatibilidade**: pipeline agora termina em `verified` (ou `verified_failed`);
  testes de S005/S007 atualizados para `implemented` como transição.

## Ajustes do deep review (F4)

- **Robustez do `verify`**: `_check_compile` captura `SyntaxError`/`ValueError`/
  `TypeError` e rejeita conteúdo vazio (antes podia crashar/aceitar vazio).
- **`test_results` deduplicado**: um resultado por AC (fail se qualquer arquivo
  daquele AC falhar), em vez de um por arquivo.
- **Fallback robusto**: `_fallback_tests` cobre critérios vazios (gera teste
  genérico) sem crashar.

## Verificação

- `pytest tests/` → 60 testes passando (5 novos + 55 de S001–S007).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S008-verifier-tests` → todos os ACs PASS.

Próximas features: S009 (GitHub PR + git_ops), S010 (ReviewType + seed).