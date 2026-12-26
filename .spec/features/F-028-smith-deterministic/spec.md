# F-028 — Smith determinístico

## Histórias de usuário
- <U-001> **Como** revisor, **quero** checagens determinísticas de código/artefatos, **para** bloquear erros objetivos antes do LLM.
- <U-002> **Como** segurança, **quero** detectar segredos e operações destrutivas, **para** impedir entregas perigosas.

## Critérios de aceite
- AC-001 — [U-001] Artefato `.py` inválido gera finding `critical` e veredito `changes_required`.
- AC-002 — [U-002] Segredo literal (sk-/AKIA/private key/password=) gera finding bloqueante.
- AC-003 — [U-002] Arquivo fora de `allowed_paths` e padrão destrutivo (`rm -rf /`) geram finding `high`.
- AC-004 — [U-001] Artefatos limpos → `approved`; revisão é determinística; findings apontam arquivo.

## Suposições
- A-001 — Entrada: lista de `{path, content}`; `allowed_paths` opcional. — confirmada
- A-002 — Sem LLM; severidades `critical/high` bloqueiam. — confirmada
- A-003 — Saída é o contrato `ReviewVerdict`. — confirmada
