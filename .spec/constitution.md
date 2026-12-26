# Constituição do produto

Regras inegociáveis da plataforma. Cada regra tem uma verificação executável
(`- scan: <comando>`). O comando deve sair com código 0 e **sem saída** quando a
regra é respeitada; qualquer saída é violação. `specs constitution scan` é o gate.

## C-TENANT-001 — Isolamento entre tenants

Nenhum dado cruza organizações. Bypass de escopo (`skip_tenant`, `all_tenants`,
`unscoped`) é proibido no código de aplicação.

- scan: python3 scripts/constitution/checks.py tenant

## C-TENANT-002 — Rotas protegidas com contexto de tenant

Rotas de dados usam `CurrentUserDep` (organização/workspace ativos) e não
expõem consultas sem escopo.

- scan: python3 scripts/constitution/checks.py route_auth

## C-LOG-001 — Sem dado sensível em log

Logs e prints não podem conter senha, token, segredo, chave, e-mail ou
documento pessoal.

- scan: python3 scripts/constitution/checks.py logs

## C-SEC-001 — Sem segredo em texto plano

Credenciais e chaves não podem aparecer como literais no código de
aplicação/servidor (`app/`, `scripts/`); vêm de ambiente/secret manager.
Placeholders conhecidos são permitidos.

- scan: python3 scripts/constitution/checks.py secrets

## C-DATA-001 — Exclusão de conta anonimiza ou remove dados pessoais

Exclusão de usuário/organização não pode preservar dado pessoal sem
anonimização.

- scan: python3 scripts/constitution/checks.py data

## C-AUTH-001 — Rotas de escrita exigem autenticação/RBAC

Rotas `POST/PUT/PATCH/DELETE` em módulos protegidos exigem contexto autenticado
(`CurrentUserDep`) e respeitam RBAC.

- scan: python3 scripts/constitution/checks.py auth

## C-OPS-001 — Sem imports privados/secretos

Não atravessar fronteiras de módulo por caminhos internos/secretos.

- scan: python3 scripts/constitution/checks.py ops

## C-GATE-001 — Sem merge automático

O default de merge é manual; não existe flag de merge automático. O humano
sempre revisa e mergeia.

- scan: python3 scripts/constitution/checks.py gate

## C-EVID-001 — Toda entrega gera evidence pack

Toda execução/entrega deve produzir evidência auditável. Até a feature do
Merovingian (F-018), a regra é verificada por declaração + teste obrigatório;
depois passa a exigir o event store.

- scan: python3 scripts/constitution/checks.py evidence

## C-LANG-001 — Artefatos em inglês; texto do usuário verbatim

Artefatos gerados (código, identificadores, docstrings, testes, docs) saem em
inglês por padrão, com override por projeto; texto fornecido pelo usuário não é
traduzido.

- scan: python3 scripts/constitution/checks.py language

## C-SANDBOX-001 — Sandbox sem host network por padrão

Execução de código do alvo não pode usar `network_mode: host` nem `--network
host`.

- scan: python3 scripts/constitution/checks.py sandbox

## C-PROV-001 — Chaves de provider fora do código/repo

Chaves de OpenRouter/OpenAI/Bedrock/AWS não podem estar no código ou no repo;
vêm de ambiente/secret manager.

- scan: python3 scripts/constitution/checks.py provider_keys
