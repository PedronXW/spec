# S003 — Onboarding de projetos

## Histórias de usuário
- U-001 — **Como** um owner/admin de uma company, **quero** adicionar um projeto informando repo/name/type, **para** que ele seja registrado na base com acesso controlado (já existente da S002) e pronto para receber demandas.
- U-002 — **Como** um owner/admin, **quero** que o onboarding **clone o repo-alvo e faça um scan de patterns/estilos** (README, `ARCHITECTURE.md`, `docs/`, `.spec/*.md`, deps/layout), **para** gerar um índice de conhecimento que a esteira (S005+) injeta no contexto das demandas.
- U-003 — **Como** um owner/admin, **quero** que cada projeto tenha um `ProjectConfig` (com `process_spec` em texto, regras por tipo de demanda — `requires_product_design_review`, `merge_policy`, `battery_level`), **para** parametrizar como as demandas daquele projeto são desenvolvidas e aprovadas.
- U-004 — **Como** um owner/admin, **quero** poder **re-rodar o scan** de um projeto manualmente, **para** atualizar o índice quando o repo-alvo muda.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] `POST /projects` cria o projeto registrado na company (persistido), sem exigir scan imediato.
- AC-002 — [U-002] `POST /projects/{id}/scan` clona o repo-alvo (quando acessível) e produz um índice de conhecimento com os arquivos-chave (README/`ARCHITECTURE.md`/`docs/`/`.spec/*.md`) persistido.
- AC-003 — [U-002] O scan detecta o tipo de projeto (linguagem/framework a partir de `pyproject.toml`/`package.json`/etc.) e armazena metadados do layout/deps.
- AC-004 — [U-003] Cada projeto possui um `ProjectConfig` persistido com `process_spec`, `merge_policy`, `battery_level` e regras por tipo de demanda (default: `ml`/`data_engineering` → `requires_product_design_review=false`).
- AC-005 — [U-003] `GET /projects/{id}/config` e `PUT /projects/{id}/config` (owner/admin do projeto) leem/atualizam o `ProjectConfig`.
- AC-006 — [U-004] `POST /projects/{id}/scan` é idempotente e pode ser re-rodado manualmente, atualizando o índice existente.

## Suposições
- A-001 — O scan roda de forma síncrona no request quando o repo é local/acessível; repos remotos privados podem requerer credenciais (falha documentada, não bloqueia criação). — confirmada
- A-002 — Índice de conhecimento = marcações de arquivos-chave + metadados (linguagem, framework, layout) em JSON; embeddings/retrieval semântico ficam para fases futuras. — confirmada
- A-003 — `ProjectConfig` nasce com defaults sensatos (merge_policy=`manual`, battery_level=`full`, process_spec vazio). — confirmada
- A-004 — Scan roda **só no onboarding + re-scan manual** (sem webhook de push na v1, D12). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: repo-alvo de teste = repo local Python+pytest criado para validar o ciclo. — confirmada