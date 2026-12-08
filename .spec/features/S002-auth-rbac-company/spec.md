# S002 — Auth + RBAC + Company

## Histórias de usuário
- U-001 — **Como** um usuário, **quero** me registrar criando uma Company (eu viro **owner**) e depois fazer login com email/senha recebendo um **JWT**, **para** acessar o sistema com identidade.
- U-002 — **Como** o owner de uma Company, **quero** adicionar membros à company com papel (`owner | admin | member`) e adicionar membros a projetos com papel (`owner | admin | member`), **para** controlar quem acessa o quê.
- U-003 — **Como** um admin/member, **quero** que rotas protegidas exijam um token JWT válido e que permissões (`project:configure_reviews`, `review:type_manage`, `demand:create/start/review`) sejam verificadas por papel, **para** que só quem tem permissão execute ações sensíveis.
- U-004 — **Como** um member da Company A, **quero** não enxergar dados de membros/projetos da Company B, **para** garantir isolamento entre companies (multi-tenancy).

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] `POST /auth/register` cria uma Company + usuário owner (senha com hash bcrypt) e retorna um token JWT.
- AC-002 — [U-001] `POST /auth/login` com credenciais válidas retorna JWT (access + refresh); senha incorreta ou email inexistente → `401`.
- AC-003 — [U-002] `POST /company/members` (owner/admin) adiciona membro à company com `company_role`; apenas owner cria admins.
- AC-004 — [U-002] `POST /projects/{id}/members` (owner/admin do projeto) adiciona membro com `role` de projeto.
- AC-005 — [U-003] Endpoints protegidos rejeitam request sem token (`401`) e com token inválido/expirado (`401`).
- AC-006 — [U-003] Guard de permissão (`require_project_role`) bloqueia ação sem o papel exigido (`403`).
- AC-007 — [U-004] Member da Company A recebe `404` ao acessar recursos da Company B (isolamento — não revela existência).

## Suposições
- A-001 — Reset de senha e confirmação de email ficam fora da v1 (login básico email+senha). — confirmada
- A-002 — Roles de projeto e de company compartilham o mesmo enum de valores (`owner|admin|member`). — confirmada
- A-003 — JWT secret já validado na S001 (rejeita `change-me` fora de dev). — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: `admin` gerencia membros e projetos, mas não cria admins (só owner). — confirmada