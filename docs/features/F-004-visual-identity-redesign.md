# F-004 — Identidade visual: redesign completo do frontend

## Resumo

Redesign completo do frontend: identidade visual **dark-only** com paleta
violeta/índigo, fonte Inter (self-hosted via `next/font`), ícones
**lucide-react**, componentes base refinados e telas de autenticação em
split-screen com branding.

## Critérios de aceite implementados

- **AC-001** — `globals.css` define a paleta dark-only com tokens `@theme` do
  Tailwind v4 (`background`, `surface`, `edge`, `foreground`, `primary`,
  `success`, `warning`, `danger`, `info`, `neutral` + variantes `-soft`);
  o fallback light (`prefers-color-scheme`) foi removido.
- **AC-002** — Fonte Inter carregada via `next/font/google` e aplicada como
  `--font-inter` / `--font-sans` no `app/layout.tsx`.
- **AC-003** — `components/ui.tsx` exporta todos os componentes base no tema
  dark novo (Button com 4 variantes, Card/Header/Body, Badge, Input, Textarea,
  Select, Label, Spinner, EmptyState, Modal). Módulo `components/cn.ts`.
- **AC-004** — `components/sidebar.tsx` usa ícones lucide, logo com quadrado
  violeta e item ativo com fundo `primary-soft`; sem light mode.
- **AC-005** — `app/(panel)/layout.tsx` mantém o layout de painel com fundo
  escuro (`bg-background`) usando o novo Sidebar.
- **AC-006** — `app/login` e `app/register` em split-screen: painel de
  branding (gradiente violeta/índigo + logo) à esquerda e formulário em card.
- **AC-007** — Dashboard global, página de projetos e dashboard do projeto
  usam os novos componentes/cards no tema dark.
- **AC-008** — `components/project-charts.tsx` usa as cores do tema
  (`var(--color-primary)`, grid `edge-soft`, axis `foreground-dim`, tooltip
  dark) nos 3 gráficos.
- **AC-009** — `app/(panel)/demandas/[id]/page.tsx` estilizada no novo tema
  (badges de status, blocos de revisão, pre, links).
- **AC-010** — `lib/status.ts` repaleta os 16 estados da esteira para o tema
  dark (labels preservados) usando tokens `-soft`/`-soft` + `info/primary/
  success/warning/danger/neutral`.
- **AC-011** — `lucide-react` adicionado ao `package.json` e usado em sidebar,
  stat cards, botões e empty states.
- **AC-012** — Frontend compila (`npm run build`) e passa no lint (`npm run
  lint`) com a nova identidade.

## Notas técnicas

- Dependências novas: `lucide-react`.
- Fonte: `next/font/google` Inter com `variable: "--font-inter"` (self-hosted,
  sem request externo no browser).
- Não há backend envolvido; `frontend/lib/auth.ts` (mudança pré-existente) não
  foi alterado.