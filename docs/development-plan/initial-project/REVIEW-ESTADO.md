# Revisão Geral — Estado atual vs Planejado

> Auditoria do que foi desenvolvido contra o `SPECS-PLAN.md`. Para entender o que está de
> acordo, o que está incompleto e o que está **fora do rumo** antes da re-arquitetura.

Legenda: ✅ de acordo · ⚠️ parcial/incompleto · ❌ fora do plano/direção errada

## 1. Visão & arquitetura

| Planejado | Estado | Status |
|---|---|---|
| Backend = **control plane, fonte de verdade** (features, ACs, status, configs da empresa no backend) | Backend existe, mas hoje a **fonte de verdade é o `.spec/` local em arquivos TSV**; o backend é in-memory/FileStore (JSON) e só orquestra metadata | ❌ **Fora**: o usuário pediu explicitamente backend como fonte de verdade + Postgres |
| Código nunca sai do git da empresa; LLM na borda | ✅ engine/drivers rodam local | ✅ |
| **Postgres** como banco | Nenhum banco real — `store.ts` in-memory + `file-store.ts` (JSON). Postgres só UP agora (Docker, porta 5433) | ❌ **Fora** |
| Features/ACs/status/processo no backend | ACs vão para `criteria.reg`/`trace.tsv` locais; backend só replica | ❌ **Fora** |
| Configurações e padrões da empresa/projeto no backend | `constitution.md`/`project rules` ficam **locais** (arquivos) | ❌ **Fora** |

## 2. Modos de uso

| Planejado | Estado | Status |
|---|---|---|
| Modo 1 (dev individual) grátis | Funciona via CLI + UI | ✅ mas ver UX abaixo |
| Modo 2 (time via board) pago | Backend + API + orquestrador rodando (mock board) | ⚠️ fonte de verdade errada |
| **UI local = interface ao backend; "pronto pra começar" → automação → notificação + worktree** | UI lê **arquivos locais**, não o backend; **não existe** fluxo "ready to start" automatizado nem notificação | ❌ **Fora** — é o coração do que falta |

## 3. UX / produto

| Planejado | Estado | Status |
|---|---|---|
| Fluido: escrever → rodar checks → entregar | Fluxo = **ritual de 7+ comandos** (`init/new/gate/prove/proof/review/commit`) + UI quebrada e limitada | ❌ **Fora** — reclamação central do usuário |
| UI guiada, poucos cliques | UI existe mas é fragmentada e não orquestra o fluxo; não automatiza nem notifica | ❌ **Fora** |
| Worktree à parte p/ revisão | `worktree.ts` existe no engine mas **não integrado ao fluxo da UI/backend** | ⚠️ peça existe, não integrada |
| Agente/CLI só para power users e agentes | CLI é o caminho principal | ❌ invertido |

## 4. Peças que estão de acordo (manter)

| Peça | Onde | Nota |
|---|---|---|
| Engine de veredito mecânico (gates, proof, strict-skip) | `engine/gates.ts`, `engine/proof.ts` | ✅ núcleo do valor, mantém |
| FS marker State machine | `engine/feature.ts` | ✅ reaproveitável |
| Secrets Firewall + specread | `engine/security/*` (dento de `recon/`? não — `security/` existe via `recon`?) — na verdade `engine/src/security/` | ✅ mantém |
| F0 one-shot + loop com teto/stall | `engine/f0.ts`, `engine/loop.ts` | ✅ mantém |
| Recon determinístico + pipeline 6 agentes | `engine/recon*.ts` | ✅ mantém, p/ backend |
| Drivers opencode/claude; adapters github/mock | `agent-drivers`, `board-adapters` | ✅ mantém |
| Delivery summary | `backend/delivery.ts` | ✅ mantém, o `não analisado` placeholders ficam |
| Nova automação necessária | — | Fluxo "ready to start" (não existe) |

## 5. O que precisa ser **refeito / realocado**

1. **Persistência**: `store.ts`/`file-store.ts` (JSON/in-memory) → **movido para Postgres**. Schema: features, acs, status, events, reviews, configs.
2. **Fonte de verdade**: fluxo de leitura/escrita atual vai para arquivos locais `.spec/`. Re-orientar para: **backend = verdade; arquivos locais = cache/espelho p/ o dev**, e a UI/CLI falam com o backend.
3. **Configs da empresa** (`constitution.md`, project rules, preset de artefato, padrões) → tabela no backend, entregues ao executar feature.
4. **Fluxo automatizado**: endpoint "assumir/começar" → backend agenda/roda (ninguém executa build no servidor; despacha p/ executor/dev) → status "pronto p/ revisão" → **notifica** → mudanças numa **worktree**.
5. **UX**: UI vira o produto (criar → ACs → rodar checks → entregar); CLI fica 2º plano.

## 6. Bugs conhecidos na UI (a corrigir na re-escrita)
- Fonte de dados da UI = arquivos locais (não backend).
- Health/proof limitado (mostra registro, não execução).
- Sem notificação de "pronto pra revisão".
- Sem fluxo de "iniciar cumprimento" (`ready to start`).

## 7. Conclusão
- **De acordo (60%)**: motor (gates/proof/security/recon/drivers), manutenível.
- **Fora do rumo (40%)**: fonte de verdade, persistência (Postgres), configs no backend, automação "ready→notify→worktree", e toda a UX.
- **Ação**: re-arquitetar em: (1) schema Postgres + repo layer, (2) backend como API-orquestrador (mudanças/estado/configs no banco), (3) UI+CLI consumindo backend com fluxo automatizado, (4) reorganizar módulos existentes sem perder o motor.

*Gerado em 2026-11-22 como ponto de partida da re-arquitetura.*