# F-006 — Gestão da empresa e de revisões no frontend

Adiciona ao frontend os pontos de gestão que estavam ausentes: uma tela de
**empresa** (nome editável + membros com adicionar/mudar cargo/remover) e o
gerenciamento de **revisões** em dois escopos — o catálogo da empresa
(`/revisoes`, exposto no menu) e uma **aba dedicada** dentro do projeto.

Para sustentar as telas, o backend ganha endpoints de empresa (info, edição,
cargo de membro, remoção de membro) e o `DELETE` de `ReviewType` com limpeza de
slugs órfãos nas configurações de projetos.

## Critérios de aceite implementados

- **AC-001** — `GET /company` retorna `id`, `name` e `members_count` da empresa do ator (qualquer membro autenticado). _(dono: T-COMPANY)_
- **AC-002** — `PUT /company` atualiza o `name` (owner/admin); demais cargos → 403; nome vazio → 422. _(dono: T-COMPANY)_
- **AC-003** — `PUT /company/members/{user_id}/role` muda o cargo com regras (só owner designa owner/admin; não rebaixa o último owner). _(dono: T-MEMBERS)_
- **AC-004** — `DELETE /company/members/{user_id}` remove o membro (owner/admin; nunca a si mesmo nem o último owner); memberships do projeto são removidas. _(dono: T-MEMBERS)_
- **AC-005** — `DELETE /review-types/{slug}` remove o tipo da empresa e limpa o slug órfão dos `ProjectConfig`; 404 se não pertence à empresa. _(dono: T-REVIEWTYPES)_
- **AC-006** — A sidebar expõe "Empresa" (→ `/empresa`) e "Revisões" (→ `/revisoes`). _(dono: T-FRONT)_
- **AC-007** — `/empresa` mostra o nome (editável) e os membros com adicionar/mudar cargo/remover. _(dono: T-FRONT)_
- **AC-008** — `/revisoes` ("Revisões (empresa)") permite criar/editar/excluir com confirmação; seed permanece. _(dono: T-FRONT)_
- **AC-009** — A página do projeto tem abas com aba "Revisões" dedicada; aponta para `/revisoes` quando o catálogo está vazio. _(dono: T-FRONT)_

## Notas técnicas

- **`app/api/schemas/__init__.py`**: novos `CompanyOut`, `CompanyUpdate` (valida
  nome não vazio), `MemberRoleUpdate`.
- **`app/services/company.py`**:
  - `get_company` — info da empresa para qualquer membro autenticado (usa `func.count` p/ `members_count`).
  - `update_company` — owner/admin via `require_company_role`.
  - `update_member_role` — owner/admin; admin não designa owner; rebaixar o último owner → `CompanyRuleError` (400).
  - `remove_member` — owner/admin; nunca a si mesmo nem o último owner; `db.delete` remove as memberships (cascade `delete-orphan`).
  - `CompanyRuleError` mapeada para 400 nas rotas.
- **`app/api/routes/company.py`**: `GET/PUT /company`, `PUT /company/members/{id}/role`, `DELETE /company/members/{id}`.
- **`app/services/review_type.py`**: `delete_review_type` remove o `ReviewType` da
  empresa e retira o slug de `ProjectConfig.review_slugs` de todos os projetos da
  mesma empresa (join `Project`), devolvendo o snapshot do tipo deletado.
- **`app/api/routes/review_types.py`**: `DELETE /review-types/{slug}` (owner/admin; 404 p/ outras empresas).
- **Frontend**:
  - `types.ts`: `Company` (id, name, members_count).
  - `endpoints.ts`: `getCompany`, `updateCompany`, `updateCompanyMemberRole`, `removeCompanyMember`, `deleteReviewType`.
  - `sidebar.tsx`: entradas "Empresa" e "Revisões" (lucide `Building2`, `FileCheck2`).
  - `app/(panel)/empresa/page.tsx` (nova): nome editável + membros (modal adicionar, select de cargo, confirmação de remoção; sem permissão → aviso).
  - `app/(panel)/revisoes/page.tsx`: título "Revisões (empresa)", edição completa (nome/descrição/prompt/modelo/temperatura/severidades/ativa) e exclusão com confirmação.
  - `app/(panel)/projetos/[id]/page.tsx`: abas "Visão geral | Demandas | Revisões | Membros"; a configuração de revisões vive na aba "Revisões" com link para `/revisoes` quando o catálogo está vazio.

## Ajustes do deep review (F4)

- **Escalonamento de privilégio (high/correctness+security)**: `update_member_role`
  passou a bloquear admin de promover `member → admin` (antes só bloqueava
  promoção a owner), alinhando com a regra de `add_company_member`.
- **Admin sobre owner (medium/security)**: admin não pode mais rebaixar nem
  remover um owner (antes podia quando havia 2+ owners) — mudanças de cargo e
  remoção de owners ficam exclusivas do owner.
- **Auto-cargo (low/security)**: owner não pode mudar o próprio cargo (400),
  consistente com o bloqueio de auto-remoção.
- **Erros silenciosos no frontend (medium/quality)**: `changeRole`, `removeMember`,
  `saveConfig` e `remove` de revisão ganharam `onError` com feedback; o `error` é
  limpo nos `onSuccess` e exibido nos modais de exclusão.
- **UI gating por cargo (low/security)**: ações de admin (editar empresa,
  adicionar/remover/mudar cargo de membro, seed/criar/editar/excluir revisões)
  só são renderizadas para owner/admin; members veem apenas leitura/aviso.
- **`except Exception` amplo removido (low)**: rotas de `/company` agora capturam
  apenas `PermissionDenied`/`NotFound`/`CompanyRuleError` (erros inesperados
  viram 500, não 400).
- **`update_company` (low/performance)**: `members_count` calculado na mesma
  sessão antes do commit (uma query a menos por `PUT /company`).
- **Queries por aba (low/performance)**: `config`/`members`/`reviewTypes` da
  página do projeto só carregam quando a aba correspondente está ativa.

## Verificação

- `pytest tests/` → 158 passando (20 novos: empresa, delete de review type e estrutura do frontend).
- `ruff check app tests` → limpo.
- `cd frontend && npm run lint && npm run build` → limpo, com rotas `/empresa` e `/revisoes` geradas.
- `specs proof F-006-gestao-empresa-revisoes` → todos os ACs PASS.
