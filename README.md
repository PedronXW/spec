# demand-pipeline

Sistema de codegen multi-projeto: recebe uma demanda, entende setor/projeto/tipo,
injeta padrões e especificações do projeto e executa a esteira completa
(classify → analyze → tests → implement → review → PR) com LangGraph, terminando
em uma revisão humana assistida por ambiente de preview e traces (Langfuse via
OpenTelemetry).

## Documentação

- [Arquitetura e decisões](./docs/DESIGN.md) — visão completa, decisões registradas (D1–D24) e roadmap `/specs` (S001–S013).

## Stack

Python 3.12 · FastAPI + Typer · LangGraph · SQLAlchemy/Alembic · Postgres ·
Redis · Celery · Docker · PyGithub · LangChain (LLM agnóstico, default Ollama) ·
OpenTelemetry + Langfuse (observabilidade) · Pydantic v2 · JWT + RBAC + Company.

## Roadmap

O desenvolvimento segue o fluxo spec-anchored (skill `/specs`). Veja a tabela
completa de features (S001–S013) em [docs/DESIGN.md](./docs/DESIGN.md#10-roadmap-de-desenvolvimento-fluxo-spec-anchored-specs).