# S007 — Implementer (sandbox)

Feature que adiciona o nó `implement` à esteira: após `analyzed`, produz a
mudança (arquivos) da demanda via LLM estruturado (FileChange[]) e aplica num
sandbox isolado (`SandboxProvider`), registrando os arquivos alterados na
demanda.

## Critérios de aceite implementados

- **AC-001** — Nó `implement` produz `FileChange[]` (path+content) e persiste em `implementation`. _(dono: T-IMPLEMENT)_
- **AC-002** — Interface `SandboxProvider` (ABC) + `LocalSandboxProvider` (temp dir, sem Docker) usada nos testes. _(dono: T-SANDBOX)_
- **AC-003** — `implement` executa no sandbox (`prepare`/`apply`) e registra os arquivos alterados. _(dono: T-IMPLEMENT)_
- **AC-004** — Demanda avança para `implemented`; `status_history` registra. _(dono: T-IMPLEMENT)_

## Notas técnicas

- **`app/runner/sandbox.py`**: `SandboxProvider` (ABC com `prepare`/`apply`) +
  `LocalSandboxProvider` (TemporaryDirectory). Docker provider fica para
  evolução.
- **`app/pipeline/nodes/implement.py`**: LLM estruturado `Implementation`
  (lista de `FileChange`); fallback determinístico (módulo python a partir do
  título); captura `LLMUnavailableError`/`ValidationError`.
- **Grafo**: `classify → knowledge → analyze → implement → END`.
- **Modelo `Demand`**: coluna `implementation` (JSON).
- **Compatibilidade**: o pipeline agora termina em `implemented`; testes de
  S004/S005/S006 atualizados para validar `analyzed` como transição no histórico.

## Ajustes do deep review (F4)

- **Segurança (path traversal, high)**: `LocalSandboxProvider.apply` agora resolve
  e valida o caminho — rejeita caminhos absolutos e caminhos que escapam do
  workdir (`../`), com teste dedicado.
- **Contexto do LLM**: prompt do `implement` inclui `knowledge` (paridade com
  `analyze`).
- **Docstring**: `PipelineService.run` atualizado para
  `classify → knowledge → analyze → implement`.

## Verificação

- `pytest tests/` → 55 testes passando (6 novos + 49 de S001–S006).
- `ruff check app/ tests/` → limpo.
- `mypy app/` → sem erros.
- `specs proof --strict S007-implementer-sandbox` → todos os ACs PASS.

Próximas features: S008 (verifier — testes por AC), S009 (GitHub PR).