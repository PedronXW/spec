# F-003 — Reestruturação do frontend + dashboard de projeto

## Histórias de usuário
- U-001 — **Como** um usuário logado, **quero** um menu lateral enxuto com apenas Dashboard, Projetos e Configurações de usuário, **para** navegar com clareza sem rotas de baixa frequência.
- U-002 — **Como** um usuário, **quero** ver na listagem de projetos apenas os projetos aos quais tenho acesso, **para** não enxergar projetos de outros times.
- U-003 — **Como** um usuário com acesso a um projeto, **quero** uma dashboard do projeto com descrição, repositório, gráficos e demandas, **para** acompanhar tudo do projeto em um só lugar.
- U-004 — **Como** um usuário, **quero** uma página de configurações com meu perfil, troca de senha e sair da sessão, **para** gerir minha conta.
- U-005 — **Como** um membro de um projeto, **quero** acessar demandas e membros dentro do dashboard do projeto, **para** manter o contexto por projeto.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] O menu lateral (`sidebar.tsx`) exibe apenas os itens Dashboard, Projetos e Configurações de usuário (não exibe mais Demandas, Revisões automáticas e Membros).
- AC-002 — [U-002] `GET /projects` (backend) retorna apenas os projetos acessíveis ao usuário: owner/admin da empresa vêem todos; demais vêem só os projetos onde são membros.
- AC-003 — [U-003] A página `/projetos/[id]` é uma dashboard do projeto que exibe nome, `repo_description` (descrição), `repo_url`, contadores e gráficos derivados das demandas do projeto (distribuição por status, evolução temporal, vereditos de revisão).
- AC-004 — [U-003] A dashboard do projeto lista as demandas do projeto e oferece a ação "Nova demanda" (fluxo movido de `/demandas`).
- AC-005 — [U-005] A dashboard do projeto dá acesso aos membros do projeto (fluxo movido de `/membros`, scoped por projeto).
- AC-006 — [U-004] A página `/configuracoes` exibe o perfil do usuário (email e cargo) vindo de `GET /users/me`.
- AC-007 — [U-004] `POST /auth/change-password` (backend) permite trocar a senha do usuário autenticado: com a senha atual correta e a nova válida, a senha é atualizada; senha atual incorreta → erro.
- AC-008 — [U-004] A página `/configuracoes` permite "Sair" (signOut) com retorno ao `/login`.
- AC-009 — [U-003] O frontend compila e passa no lint com os novos componentes (gráficos via recharts) e novas rotas.

## Suposições (todas confirmadas)
- A-001 — A "descrição" do projeto exibida no dashboard vem de `repo_description` do `ProjectConfig` (não é criado campo novo). — confirmada
- A-002 — A prova mecânica dos ACs de frontend é `npm run build` + `npm run lint` (não há infra de teste E2E no frontend); ACs de backend usam pytest. — confirmada
- A-003 — Gráficos são implementados com `recharts` (nova dependência no frontend). — confirmada
- A-004 — O filtro de acesso de `GET /projects` vale para qualquer usuário: member sem membership não vê o projeto; owner/admin da empresa (sem membership) vêem todos. — confirmada
- A-005 — O dashboard do projeto é acessível a qualquer usuário com acesso ao projeto (member inclusive); config permanece restrita a owner/admin do projeto. — confirmada

## Perguntas em aberto (todas resolvidas)
- Q-001 — Resolvida (usuário): dividir em 2 specs — Spec 1 (esta) com sidebar+dashboard+config+filtro; Spec 2 com revisões por projeto. — confirmada
- Q-002 — Resolvida (usuário): revisões e membros devem ser por projeto, não globais; revisões ficam na Spec 2. — confirmada
- Q-003 — Resolvida (usuário): descrição do projeto vem de `repo_description`. — confirmada
