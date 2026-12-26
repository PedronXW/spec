# F-016 — Constituição do produto

## O que foi feito

Substituímos o preset de educação (aluno/LGPD) por uma constituição do produto
com 12 regras executáveis, e criamos os scans silenciosos que o gate
`specs constitution scan` usa.

Arquivos:
- `docs/constitution.md` — constituição versionada do produto.
- `.spec/constitution.md` — espelho local usado pelo `specs constitution`.
- `scripts/constitution/checks.py` — 12 checks executáveis (silenciosos no sucesso).
- `scripts/constitution/check_rules.py` — valida IDs/scan/ausência do preset.
- `tests/constitution/test_constitution.py` — testes dos checks e do validador.
- `tests/constitution/test_evidence_required.py` — placeholder de C-EVID-001 até F-018.

## Critérios de aceite

- **AC-001** — A constituição contém exatamente as 12 regras do produto e nenhum
  resíduo do preset de educação. Verificado por `test_constitution_has_all_rules`.
- **AC-002** — Cada regra tem `scan:` executável e `specs constitution scan` sai
  0 sem violações. Verificado por `test_scans_silent_on_repo` e pelo gate de review.
- **AC-003** — Os scans detectam violações em fixtures (segredo em texto, log
  sensível, chave de provider, merge default automático, idioma ausente, bypass de
  tenant, host network) e passam em fixture conforme. Verificado por
  `test_checks_detect_violations` e `test_checks_pass_on_compliant_fixture`.
- **AC-004** — O validador mecânico garante IDs únicos/completos e ausência do
  preset de educação. Verificado por `test_validator_rejects_incomplete`.

## Regras criadas

- C-TENANT-001 — isolamento entre tenants (sem bypass de escopo).
- C-TENANT-002 — rotas protegidas com contexto de tenant (`CurrentUserDep`).
- C-LOG-001 — sem dado sensível em log.
- C-SEC-001 — sem segredo em texto plano.
- C-DATA-001 — exclusão anonimiza/remove dado pessoal.
- C-AUTH-001 — rotas de escrita exigem autenticação/RBAC.
- C-OPS-001 — sem imports privados/secretos.
- C-GATE-001 — sem merge automático (default manual).
- C-EVID-001 — toda entrega gera evidence pack (meta até F-018).
- C-LANG-001 — artefatos em inglês; texto do usuário verbatim.
- C-SANDBOX-001 — sandbox sem host network por padrão.
- C-PROV-001 — chaves de provider fora do código/repo.

## Validação

```bash
python -m pytest tests/constitution/test_constitution.py tests/constitution/test_evidence_required.py -q
specs constitution scan
```

## Limitações / próximos passos

C-EVID-001 é verificado por declaração + teste obrigatório; a F-018 (Merovingian)
fortalece o scan para exigir o event store. Novas regras devem ser adicionadas
com `scan:` executável, sem remover as existentes.
