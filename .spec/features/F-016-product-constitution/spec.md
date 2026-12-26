# F-016 — Constituição do produto

## Histórias de usuário
- <U-001> **Como** dono do produto, **quero** que a constituição codifique isolamento multi-tenant, segredos, evidência, linguagem, sandbox e gate humano, **para** que toda spec seja verificada por regras executáveis.
- <U-002> **Como** agente do fluxo /spec, **quero** que cada regra tenha um `scan:` silencioso e executável, **para** que “pronto” seja exit code e não opinião.
- <U-003> **Como** mantenedor, **quero** remover o preset de educação (aluno/LGPD), **para** não bloquear specs com regras irrelevantes ao SaaS.

## Critérios de aceite
- AC-001 — [U-001] A constituição contém exatamente 12 regras do produto (C-TENANT-001/002, C-LOG-001, C-SEC-001, C-DATA-001, C-AUTH-001, C-OPS-001, C-GATE-001, C-EVID-001, C-LANG-001, C-SANDBOX-001, C-PROV-001) e nenhuma regra de educação/aluno.
- AC-002 — [U-002] Cada regra tem uma linha `scan:` executável; `specs constitution scan` sai com exit 0 e sem violações.
- AC-003 — [U-002] Os scans detectam violações em fixtures (segredo em texto, log sensível, chave de provider, merge default automático, política de idioma ausente, bypass de tenant, host network) e passam em fixtures conformes.
- AC-004 — [U-003] Um validador mecânico garante IDs únicos e completos e que o preset de educação foi removido; o teste falha se faltar/sobrar regra.

## Suposições
- A-001 — O preset de educação é substituído por regras do produto. — confirmada
- A-002 — Scans são grep/scripts e devem imprimir nada em caso de sucesso. — confirmada
- A-003 — Regras de comportamento usam scripts silenciosos; regras positivas ainda não implementadas usam meta-checagem até a feature correspondente. — confirmada
- A-004 — O banco local e a migração de tenancy ficam fora desta spec (F-019/F-020). — confirmada

## Perguntas em aberto
- Nenhuma.
