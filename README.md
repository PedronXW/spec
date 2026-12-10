# demand-pipeline

Sistema de codegen multi-projeto: recebe uma demanda, entende setor/projeto/tipo,
injeta padrões e especificações do projeto e executa a esteira completa
(classify → analyze → tests → implement → review → PR → review humano) com
LangGraph, terminando em uma revisão humana assistida por ambiente de preview e
traces (Langfuse via OpenTelemetry).

## Status

Roadmap **S001–S013 concluído e publicado na `main`** + **painel web (frontend Next.js)**.
A esteira roda `created → … → pr_ready → reviewed → in_review → approved|rejected`,
com bateria de revisões automáticas (ReviewType configuráveis), PR no GitHub e
merge conforme `merge_policy`.

## Frontend (painel web)

- **`frontend/`** — Next.js 16 (App Router) + TypeScript + Tailwind, painel de apoio
  ao consumo da API: login/registro, dashboard, demandas (criar/acompanhar/revisar),
  projetos (scan/config/membros), revisões automáticas e membros.
- Auth via **NextAuth/Auth.js v5** (provider custom contra o backend); dados com
  **TanStack Query** (polling da esteira).
- Como rodar: `cd frontend && npm install && cp .env.local.example .env.local && npm run dev`.

## Documentação

- [Arquitetura e decisões](./docs/DESIGN.md) — visão completa, decisões registradas (D1–D24), roadmap `/specs` (S001–S013) e estado atual.

## Stack

Python 3.12 · FastAPI + Typer · LangGraph · SQLAlchemy · Postgres ·
Redis · Celery · Docker · PyGithub · LangChain (LLM agnóstico, default Ollama) ·
OpenTelemetry + Langfuse (observabilidade) · Pydantic v2 · JWT + RBAC + Company.
Frontend: Next.js · TypeScript · Tailwind · NextAuth/Auth.js · TanStack Query.

## Roadmap

O desenvolvimento segue o fluxo spec-anchored (skill `/specs`). Veja a tabela
completa de features (S001–S013) e o estado atual em
[docs/DESIGN.md](./docs/DESIGN.md#10-roadmap-de-desenvolvimento-fluxo-spec-anchored-specs).