# F-003 — Reestruturação do frontend + dashboard de projeto

## Resumo

Reestrutura o painel frontend: o menu lateral passa a ter apenas **Dashboard,
Projetos e Configurações de usuário**; a listagem de projetos agora respeita o
acesso do usuário (backend); a página de um projeto virou uma **dashboard** com
descrição, repositório, contadores, gráficos (recharts) e as demandas do
projeto; foi criada a página de **Configurações de usuário** com perfil, troca
de senha e sair da sessão.

## Critérios de aceite implementados

- **AC-001** — Menu lateral (`sidebar.tsx`) exibe apenas Dashboard, Projetos e
  Configurações de usuário (removidos Demandas, Revisões automáticas e Membros).
- **AC-002** — `GET /projects` filtra por acesso: owner/admin da empresa vêem
  todos os projetos; demais usuários vêem só os projetos onde são membros
  (`list_by_company_for_user` no `ProjectRepository`).
- **AC-003** — `/projetos/[id]` é uma dashboard com nome, `repo_description`
  (campo `description` no `ProjectOut`), `repo_url`, contadores e 3 gráficos
  (status das demandas, evolução temporal por dia, vereditos de revisão).
- **AC-004** — A dashboard lista as demandas do projeto e oferece "Nova
  demanda" (fluxo movido da página `/demandas`, removida).
- **AC-005** — A dashboard dá acesso aos membros do projeto (fluxo movido da
  página `/membros`, removida; dados de `GET /projects/{id}/members`).
- **AC-006** — `/configuracoes` exibe o perfil (email e cargo) via `GET /users/me`.
- **AC-007** — `POST /auth/change-password` troca a senha com a atual correta;
  senha incorreta → 400; sem token → 401.
- **AC-008** — `/configuracoes` permite "Sair" (signOut para `/login`).
- **AC-009** — Frontend compila e passa no lint com recharts e novas rotas
  (`/configuracoes`, dashboard de projeto).

## Notas técnicas

- `DemandOut` ganhou `created_at` (ISO) para alimentar o gráfico de evolução temporal.
- `ProjectOut` ganhou `description` (vem do `repo_description` do `ProjectConfig`).
- Dependência nova no frontend: `recharts` (gráficos).
- Página `/demandas/[id]` (detail) permanece e é linkada pela dashboard do projeto.
- A página `/revisoes` permanece (será tratada na Spec 2 — revisões por projeto).