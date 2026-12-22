# F-014 — Retry diff-aware

## AC-001 — load_repo_files
- `app/projects/context.py` adiciona `load_repo_files(repo_url, max_files=200)`.
- Repo local permitido → mapa caminho→conteúdo; URL inválida/falha de clone → `{}`.
- Usa a mesma validação/allowlist do contexto e ignora binários/dirs de build.

## AC-002 — Retry quando idêntico
- `implement`, após o retry de arquivos faltantes, compara os arquivos gerados com
  `load_repo_files`.
- Se **todos** forem idênticos ao repo, faz um retry com prompt "sua saída é idêntica;
  implemente a mudança real" e usa o novo resultado (se não vazio).
- Mantém o PR sem mudança bloqueado no provider como segunda barreira.

## AC-003 — Sem retry desnecessário
- Se ao menos um arquivo mudou, não há retry.
- Sem LLM/repo indisponível, não há retry.

## Limitações
- Comparação textual exata, no máximo 1 retry.
- Chunking completo de arquivos grandes ainda não; o retry cobre eco/no-op.
- `load_repo_files` clona de novo (custo de I/O); aceitável para o tamanho atual.
