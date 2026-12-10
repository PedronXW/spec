# Demand Pipeline — Painel web (frontend)

Painel de apoio ao [Demand Pipeline](../README.md): login/registro, dashboard,
demandas (criar/acompanhar/revisar), projetos (scan/config/criar repositório),
revisões automáticas e membros.

## Stack

Next.js 16 (App Router) · TypeScript · Tailwind CSS · NextAuth/Auth.js v5 ·
TanStack Query.

## Começando

```bash
npm install
cp .env.local.example .env.local   # ajuste NEXT_PUBLIC_API_URL e NEXTAUTH_SECRET
npm run dev                          # http://localhost:3000
```

## Variáveis de ambiente (`.env.local`)

| Variável | Descrição |
|----------|-----------|
| `NEXT_PUBLIC_API_URL` | URL do backend (usada no proxy de dev) |
| `NEXTAUTH_URL` | URL pública do frontend (ex. `http://localhost:3000`) |
| `NEXTAUTH_SECRET` | segredo de assinatura da sessão (gere com `openssl rand -base64 32`) |

## Integração com a API

- O painel chama a API via proxy **`/api/backend/*`** (rewrite no
  `next.config.ts`) → sem CORS no dev.
- Autenticação via **NextAuth (provider credentials)** contra
  `POST /auth/login`; a sessão carrega `accessToken`/`refreshToken` e o perfil
  (`company_id`, `company_role`) para chamadas autenticadas.
- Dados com **TanStack Query**; o detalhe da demanda usa **polling** para
  acompanhar a esteira em tempo real.

## Estrutura

```
app/
├── login/ register/          # auth (NextAuth + criação de empresa)
├── (panel)/
│   ├── page.tsx              # dashboard
│   ├── projetos/             # listar/criar (+ criar repo privado), detalhe + config
│   ├── demandas/             # listar/criar, detalhe (timeline/ACs/testes/PR/review/preview)
│   ├── revisoes/             # ReviewTypes da bateria
│   └── membros/              # acessos da empresa
lib/
├── api/                      # cliente HTTP tipado (client, endpoints, use-api)
├── auth.ts                   # NextAuth config
├── status.ts                 # helpers de exibição dos estados da esteira
└── types.ts                  # tipos espelhando os schemas Pydantic
components/
├── ui.tsx                    # componentes base (Button, Card, Badge, Modal...)
└── sidebar.tsx               # navegação do painel
```

## Comandos

```bash
npm run dev    # servidor de desenvolvimento
npm run build  # build de produção (inclui typecheck)
npm run lint   # eslint
```
