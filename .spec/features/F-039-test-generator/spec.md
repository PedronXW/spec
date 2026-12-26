# F-039 — Arquiteto: gerador de testes

## Histórias de usuário
- <U-001> **Como** Arquiteto, **quero** gerar testes estruturais determinísticos, **para** validar arquivos/seções sem LLM.
- <U-002> **Como** segurança, **quero** rejeitar entradas vazias, **para** não gerar testes inválidos.

## Critérios de aceite
- AC-001 — [U-001] `generate_file_test` gera teste read-only que lê o arquivo e afirma não-vazio; determinístico.
- AC-002 — [U-001] `generate_sections_test` afirma cada seção `## <seção>` (case-insensitive) com ac_id.
- AC-003 — [U-002] Caminho/seções vazios geram `ToolError`.

## Suposições
- A-001 — Testes usam pathlib e são read-only. — confirmada
- A-002 — Sem LLM; determinístico. — confirmada
- A-003 — Saída `{path, content, ac_id}`. — confirmada
