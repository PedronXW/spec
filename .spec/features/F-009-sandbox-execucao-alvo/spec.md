# F-009 — Sandbox de execução do alvo

## Histórias de usuário
- <U-001> **Como** engenheiro da plataforma, **quero** executar os testes do projeto-alvo em um container isolado, **para** instalar as dependências do alvo sem executar código não confiável no worker.
- <U-002> **Como** operador, **quero** ligar/desligar o sandbox por configuração, **para** manter o fallback local e a compatibilidade.

## Critérios de aceite
- AC-001 — [U-001] `DockerSandboxProvider` executa o pytest no `sandbox_image` com o workdir montado, limites e `cap_drop`, retornando saída/exit.
- AC-002 — [U-001] `verify` usa Docker quando `SANDBOX_PROVIDER=docker`, instala `pytest` + projeto-alvo no container; falha de infraestrutura **falha fechado** por padrão; fallback local só com `SANDBOX_FALLBACK_LOCAL=true` e nota registrada; timeout do container é falha (não fallback).
- AC-003 — [U-002] O worker no Compose (override de sandbox) monta o Docker socket e expõe `SANDBOX_PROVIDER`/`SANDBOX_IMAGE`; a documentação descreve o default `local` e o modo `docker`.

## Suposições
- A-001 — O Docker socket está disponível no worker quando `SANDBOX_PROVIDER=docker`. — confirmada
- A-002 — O container usa rede bridge (pip), `--rm`, limites de memória/pids, `cap_drop=ALL` e `no-new-privileges`. — confirmada
- A-003 — O fallback local (venv atual) permanece quando Docker não está disponível. — confirmada
- A-004 — `SANDBOX_IMAGE` default é `python:3.12-slim`. — confirmada

## Perguntas em aberto
- Nenhuma.
