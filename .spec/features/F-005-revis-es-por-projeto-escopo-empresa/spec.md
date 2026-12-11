# F-005 — revisões por projeto (escopo empresa)

## Histórias de usuário
- U-001 — **Como** um owner/admin, **quero** configurar as revisões (prompts) de um projeto escolhendo de um catálogo de revisões da minha empresa, **para** que cada projeto aplique apenas as revisões relevantes, reaproveitando a configuração entre múltiplos projetos.
- U-002 — **Como** um owner/admin, **quero** que cada revisão criada pertença à minha empresa (não global), **para** que diferentes empresas tenham baterias independentes.
- U-003 — **Como** um member, **quero** que a esteira execute apenas as revisões selecionadas pelo projeto, **para** que o veredito reflita as regras daquele projeto.

## Critérios de aceite
> Critérios são registrados mecanicamente (AC-### → story → semântica técnica → dono T-###)
> — edite `criteria.reg` e reflita aqui por legibilidade ponto a ponto.

- AC-001 — [U-002] `ReviewType` ganha escopo por empresa (`company_id`); o seed e o CRUD criam/listam/retornam apenas revisões da empresa do ator.
- AC-002 — [U-001] `ProjectConfig.process_spec` (texto único) é substituído por uma lista de revisões selecionadas (refs a `ReviewType` da empresa) que o projeto aplica.
- AC-003 — [U-001] `ProjectConfig.battery_level` é removido em model, schema, service e frontend.
- AC-004 — [U-003] O nó `review_battery` roda apenas as revisões selecionadas pelo projeto (não `list_all()` global), consolidando o veredito sobre esse subconjunto.
- AC-005 — [U-001] `GET/PUT /projects/{id}/config` expõe e atualiza a seleção de revisões do projeto; frontend do projeto refletido.

## Suposições (status: aberto|confirmada|rejeitada)
- A-001 — `ReviewType` ganha `company_id` (FK `companies`); as revisões base (`is_base=true`) são seedadas por empresa e o CRUD filtra por `company_id` do ator. — confirmada
- A-002 — Seleção de revisões do projeto = lista de `slug` de `ReviewType` da mesma empresa; default = as 6 bases seedadas. — confirmada
- A-003 — Sem dados de produção relevantes em dev; o `process_spec` legado (vazio) é apenas removido, sem migração de dados. — confirmada
- A-004 — Unicidade do `slug` passa a ser por `(company_id, slug)`; o unique global é removido para permitir o mesmo slug em empresas diferentes. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: empresa sem revisões seedadas retorna lista vazia até `POST /review-types/seed`; seed permanece manual por endpoint (consistente com S010 A-001/Q-001). — confirmada