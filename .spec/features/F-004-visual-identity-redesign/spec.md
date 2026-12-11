# F-004 — Identidade visual: redesign completo do frontend

## Histórias de usuário
- U-001 — **Como** um usuário do painel, **quero** uma interface escura e moderna com paleta violeta/índigo, **para** ter uma identidade visual coerente e agradável.
- U-002 — **Como** um usuário, **quero** componentes base (botões, cards, inputs, modais, badges, spinners, empty states) com um design refinado e consistente, **para** navegar e operar com conforto.
- U-003 — **Como** um usuário, **quero** um menu lateral e um layout com ícones e navegação destacada, **para** identificar rapidamente onde estou.
- U-004 — **Como** um usuário, **quero** telas de login/registro com branding e split-screen, **para** ter uma primeira impressão profissional.
- U-005 — **Como** um usuário, **quero** dashboards e gráficos com as novas cores do tema, **para** interpretar as métricas do projeto com clareza.
- U-006 — **Como** um usuário, **quero** a página de detalhe da demanda no novo tema, **para** ter consistência visual em todo o fluxo.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] `globals.css` define a paleta dark-only (fundo escuro, superfícies, bordas, primária violeta/índigo) com tokens `@theme` do Tailwind v4; o fallback light é removido.
- AC-002 — [U-001] A fonte Inter é carregada via `next/font/google` e aplicada como `--font-sans` no tema.
- AC-003 — [U-002] `components/ui.tsx` exporta Button (variants primary/secondary/danger/ghost), Card, CardHeader, CardBody, Badge, Input, Textarea, Select, Label, Spinner, EmptyState e Modal — todos no tema dark novo.
- AC-004 — [U-003] `components/sidebar.tsx` usa ícones lucide, item ativo com fundo violeta/índigo e exibe o estado atual da navegação; sem light mode.
- AC-005 — [U-003] `app/(panel)/layout.tsx` mantém o layout de painel com fundo escuro e usa o novo Sidebar.
- AC-006 — [U-004] `app/login` e `app/register` usam split-screen com branding (gradiente violeta/índigo + marca) e formulário em card.
- AC-007 — [U-005] `app/(panel)/page.tsx`, `app/(panel)/projetos/page.tsx` e `app/(panel)/projetos/[id]/page.tsx` usam os novos componentes/cards no tema dark.
- AC-008 — [U-005] `components/project-charts.tsx` usa as cores do tema (stroke/fill violeta/índigo, tooltip dark) para os 3 gráficos.
- AC-009 — [U-006] `app/(panel)/demandas/[id]/page.tsx` é estilizada no novo tema.
- AC-010 — [U-001] `lib/status.ts` repaleta os 13 status para o tema dark (labels preservados).
- AC-011 — [U-002] `lucide-react` é adicionado ao package.json e usado em sidebar/empty states/modal.
- AC-012 — [U-001] O frontend compila e passa no lint (build + lint) com a nova identidade.

## Suposições
- A-001 — Prova mecânica dos ACs = `npm run build` + `npm run lint` (não há infra E2E; testes unitários leves se necessário). — aberto
- A-002 — `lucide-react` (tree-shakeable) para ícones; `next/font/google` para Inter. — aberto
- A-003 — Dark-only: o fallback `prefers-color-scheme` light é removido. — aberto
- A-004 — As páginas usam apenas componentes de `ui.tsx` (sem CSS inline novo); gráficos recharts com cores do tema. — aberto
- A-005 — Backend não muda nesta spec; `frontend/lib/auth.ts` (mudança pré-existente do usuário) não é tocado. — aberto

## Perguntas em aberto
- Q-001 — Resolvida (usuário): direção dark moderno, primária violeta/índigo, fonte Inter, ícones lucide-react. — confirmada
- Q-002 — Resolvida (usuário): dark-only (sem light fallback). — confirmada
- Q-003 — Resolvida (usuário): auth em split-screen com branding. — confirmada
- Q-004 — Resolvida (usuário): prova por build+lint. — confirmada
- Q-005 — Resolvida (usuário): 1 spec única cobrindo todo o redesign. — confirmada