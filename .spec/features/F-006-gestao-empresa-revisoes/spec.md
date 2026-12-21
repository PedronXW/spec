# F-006 — Gestão da empresa e de revisões no frontend

## Histórias de usuário
- U-001 — **Como** um owner/admin, **quero** uma tela da empresa onde vejo/edito o nome e administro os membros (adicionar, mudar cargo, remover), **para** gerenciar a equipe e a organização pelo frontend.
- U-002 — **Como** um owner/admin, **quero** gerenciar o catálogo de revisões da empresa pelo menu (criar, editar, desativar, excluir), **para** ter um lugar central e acessível das revisões no escopo da empresa.
- U-003 — **Como** um owner/admin, **quero** configurar as revisões de um projeto em uma aba dedicada, **para** separar a configuração de revisões do restante da página do projeto.

## Critérios de aceite
> Critérios são registrados mecanicamente (AC-### → story → semântica técnica → dono T-###)
> — edite `criteria.reg` e reflita aqui por legibilidade ponto a ponto.

- AC-001 — [U-001] `GET /company` retorna id, name e members_count da empresa do ator (qualquer membro autenticado).
- AC-002 — [U-001] `PUT /company` atualiza o `name` da empresa (owner/admin); demais cargos → 403; nome não vazio.
- AC-003 — [U-001] `PUT /company/members/{user_id}/role` muda o cargo do membro com regras: apenas owner designa owner/admin e altera o cargo de um owner; não é possível rebaixar o último owner nem mudar o próprio cargo.
- AC-004 — [U-001] `DELETE /company/members/{user_id}` remove o membro (owner/admin; nunca a si mesmo, nem o último owner, nem um owner por um admin); memberships do projeto são removidas.
- AC-005 — [U-002] `DELETE /review-types/{slug}` remove o tipo de revisão da empresa (owner/admin) e limpa o slug órfão de todos os `ProjectConfig` da empresa; 404 se não pertence à empresa.
- AC-006 — [U-001] A sidebar expõe as entradas "Empresa" (→ `/empresa`) e "Revisões" (→ `/revisoes`), além das atuais.
- AC-007 — [U-001] `/empresa` mostra o nome da empresa (com edição) e a lista de membros com ações de adicionar (modal), mudar cargo (select) e remover (confirmação).
- AC-008 — [U-002] `/revisoes` (cabeçalho "Revisões (empresa)") permite criar, editar (nome/descrição/prompt/model/temperature/blocking_severities/enabled) e excluir com confirmação; o seed permanece.
- AC-009 — [U-003] A página do projeto é organizada em abas com uma aba "Revisões" dedicada à configuração de revisões do projeto; aponta para `/revisoes` quando o catálogo da empresa está vazio.

## Suposições (status: aberto|confirmada|rejeitada)
- A-001 — `GET /company` é acessível a qualquer membro autenticado (exibe o nome da empresa); listar/editar membros continua exigindo owner/admin (consistente com `list_company_members`). — confirmada
- A-002 — Remover membro faz delete da row do user; `ProjectMembership` já tem `cascade="all, delete-orphan"` (demandas não referenciam o user criador, sem FK a quebrar). — confirmada
- A-003 — `DELETE /review-types/{slug}` limpa o slug de `ProjectConfig.review_slugs` (lista JSON) de todos os projetos da mesma empresa; sem migração de dados. — confirmada
- A-004 — A "aba Revisões" do projeto é uma reorganização visual da página existente (mesma API `GET/PUT /projects/{id}/config`), sem mudança de contrato. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: mudança de cargo permite promover owner? Não — apenas o owner cria/designa owner; a regra segue a atual (`add_company_member` já bloqueia owner não-owner). — confirmada
