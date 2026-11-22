# PLANO DE EXECUÇÃO — Specs

> Produto de **construção de features com rigor técnico e prova mecânica** para software houses.
> Documento único consolidado (v1) — fonte de verdade para a implementação inicial do produto.

---

## 1. Visão e tese

Automatizar a **construção de features com rigor técnico**:

- PM escreve a task (o quê + porquê + ACs + design) — ou o dev individual especifica;
- a máquina constrói seguindo rigor (TDD, testes provando critérios de aceite);
- o dev revisa (peer review);
- o "pronto" é **veredito da máquina (exit code)**, não frase.

**Não é editor, nem plataforma nova** — é um **painel de controle** que orquestra board, agentes de código e git. O desenvolvimento de verdade acontece na ferramenta preferida do dev (opencode/Claude/Cursor + editor dele); o Specs coordena a worktree, a prova e o fluxo.

**Tese comercial**: automatizar construção de features com rigor + prova mecânica; a prova vira **sinal de qualidade** que a software house mostra ao cliente (delivery summary). Alvo primário: **software houses**. Modelo: **trial 30 dias → contrato anual + ACV mínimo**.

---

## 2. Baseline do produto (decisões travadas)

| Dimensão | Decisão |
|---|---|
| Modos | **Modo 1** free (dev individual, 100% local) · **Modo 2** pago (time via board) |
| Trigger | **Pull-based, dev-initiated**: task `AVAILABLE` → dev **assume e inicia** |
| Review | **Peer review** (revisor separado) · loop com **teto** + **stall report** |
| Superfícies | **Desktop app (`.exe`, primary)** · **npm** (CLI + `specs serve`) · **Extensão VS Code** |
| Segurança | **Secrets Firewall** (allowlist, scrubber, hash-check, worktree limpa) · **specread** (manifest de leitura, fail-closed) |
| Recon | **MVP determinístico** no piloto · **full** (6 agentes, nossos modelos, zero-conteúdo) pós-piloto |
| Personalização | Estado por workspace (limpo/commitado) · Preset de artefato por projeto (limpo/MD/completa) · Project rules |
| Monetização | Trial 30d no workspace → **contrato anual + ACV mínimo** (per dev/executor ativo + fee de workspace) |
| Capital | Seed somente após validação (design partners + LOI) |

---

## 3. Personas

| Persona | Onde vive | O que faz | Instalação |
|---|---|---|---|
| **PM** | Board | Escreve task (o quê + porquê + ACs + design); move p/ "pronto pra dev"; responde F0 (1 comentário) | Nada |
| **Designer** | Board | Anexa design (Figma/arquivos) | Nada |
| **Dev** | Desktop app + agentes | Assume tasks, especifica, acompanha, peer review, aprova/fecha | Desktop app (ou npm / extensão) |
| **Software house (admin)** | Desktop app (setup) | Revisa análise inicial (recon), ativa workspace, convida devs, configura presets | Setup do time |

### Proposta de valor

| Público | Valor |
|---|---|
| Dev individual (Modo 1, free) | Padrão pessoal spec-anchored: documentação, testes, estrutura e manutenção consistentes |
| Software house / time (Modo 2, pago) | Loop produto→código fechado: throughput com prova, peer review, delivery summary pro cliente |

---

## 4. Superfícies da aplicação

```
┌─ DESKTOP APP (primary; .exe) ─────────────────────────────┐
│ Spec workspace guiado (wizard/templates/AC ao vivo)        │
│ Fila de tasks + assumir · minhas tasks · progresso        │
│ Review desk (diff + relatório 6 subagentes + peer)        │
│ Proof visibility (spec health, % ACs, trace clicável)     │
│ Painel specread (transparência de leitura + edição)       │
│ Setup/onboarding · reanálise · aprovar/fechar             │
└────────────────────────┬───────────────────────────────────┘
┌─ NPM/CLI (option) ──────────────────────────────────────┐
│ specs serve (web UI local) · specs develop (poder-user) │
│ subcomandos (init/new/gate/prove/proof/commit/review/…) │
└────────────────────────┬──────────────────────────────────┘
┌─ EXTENSÃO VS CODE (companion) ──────────────────────────┐
│ Fila, review, aprovar embutidos no editor                │
└────────────────────────┬──────────────────────────────────┘
┌─ BOARD (PM/designer) ───────────────────────────────────┐
│ Escrever/liberar task · F0 via comentários · destino do │
│ delivery summary                                        │
└────────────────────────┬──────────────────────────────────┘
   O DESENVOLVIMENTO na ferramenta preferida do dev
   (opencode/Claude/Cursor + editor) — o engine coordena
   a worktree e a prova. Não somos um editor de texto.
```

---

## 5. Arquitetura (control plane / data plane)

```
┌─ BOARD ──webhook──▶ BACKEND (cloud, control plane) ────────┐
│ metadata only: fila, assignments, F0, revisão,             │
│ delivery summary                                           │
│ NUNCA vê código · LLM NUNCA roda aqui ·                    │
│ segredos NUNCA transitam                                   │
└───┬──────────────────────────────┬─────────────────────────┘
    │ pull + heartbeat             │ events (metadata)
    ▼                              ▼
┌─ EXECUTOR (máquina do dev / ─┐  ┌─ App / Ext VS Code ──────┐
│ desktop app)                 │  │ Fila · progresso · review │
│ worktree no repo LOCAL       │  │ Aprovar/fechar            │
│ agente na borda, chaves da   │  └──────────────────────────┘
│ org · código NUNCA sai do    │
│ git da empresa               │
└──────────────────────────────┘
```

### Componentes (monorepo TypeScript)

| Pacote | Papel |
|---|---|
| `specs-engine` | FSM da feature, gates, proof runner, parsing de estado (TSV), worktree mgmt, specread, Secrets Firewall, loop de correção, drivers/adapters (interfaces). Compilado via **Bun → binário nativo** |
| `specs-backend` | Control plane: webhooks, fila, F0 relay, assignments, peer review, soft cap, estado (Postgres), auth/seats, delivery summary |
| `specs-desktop` | Tauri/Electron: painel de controle (spec workspace, fila, review, proof, specread, setup) |
| `specs-vscode` | Companion: mesma informação/controle no editor |
| `specs-cli` | `specs serve` (web UI local), subcomandos, launcher `/specs develop` |
| `specs-agent-drivers` | Interface `AgentDriver` + opencode (1º) → Claude Code → Cursor |
| `specs-board-adapters` | Interface `BoardAdapter` (webhook, comentários, status) — 1º provedor definido no M1-biz |

---

## 6. Distribuição e instalação

| Opção | Instala | Superfícies disponíveis | Público |
|---|---|---|---|
| **1. Desktop app (`.exe`) — primary** | Engine embutido + autoupdate | Workspace guiado, fila, review, proof, specread, setup | Experiência completa; sem marketplace |
| **2. npm/package** | Binário nativo por plataforma | CLI + `specs serve` (web UI local) + `/specs develop` | Devs de terminal |
| **3. Extensão VS Code** | Engine via marketplace | Fila, review, aprovar no editor | Devs que vivem no VS Code |

**Importante**:
- **Um engine, três empacotamentos** — CI gera o binário nativo uma vez, publica em instaladores, pacote npm (binom count native por SO via `optionalDependencies`) e extensão.
- Todas as opções usam o **mesmo backend e o mesmo estado** (`.spec` + metadados) — intercâmbios por preferência.
- **`.exe` é primary**, sem marketplace; npm e extensão ampliam a adoção sem assumir Node.

---

## 7. Diretrizes de segurança (não-negociáveis)

### 7.1 Secrets Firewall — garantia mecânica de "não consumido"

1. **Allowlist de segurança imutável** — `.env*`, keys, pem, secrets e afins **nunca são abertos**; nem o usuário re-inclui (specread não pode listá-los).
2. **Scrubber determinístico no edge** — antes de qualquer modelo (nosso ou do cliente), substitui `KEY=VALUE` não-placeholder, JWT, blocos de chave, strings de alta entropia por `[REDACTED]`. Executado por código, não por IA.
3. **Verificação por hash (fail-closed)** — engine lê segredos locais em memória, calcula hashes e **prova** que nenhum valor real aparece em extração/contexto antes de usar; se aparecer → **aborta**.
4. **Isolamento em worktree limpa** — build roda em git-worktree de branch limpa; arquivos locais não-commitados (`.env`) **fisicamente não existem** no ambiente de build.

### 7.2 specread — manifest de leitura (allowlist, não blacklist)

- Arquivo versionado no projeto (ex.: `.specread`) com a **lista EXATA** do que pode ser analisado/consumido por qualquer agente.
- **Não está listado ⇒ mecanicamente nunca é lido** (fail-closed).
- Segredos são bloqueados no engine e **não podem** ser re-incluídos nem pelo usuário.
- Painel no app mostra ao vivo cada arquivo: 🟢 EM USO · ⚪ PRONTO · 🚫 BLOQUEADO (segredo). O usuário **remove arquivos do envelope** (encolher) ou aceita sugestões do engine (ampliar).
- **`specignore` não existe** — o specread é o contrato único.

### 7.3 Testes com segredos (nuance resolvida)

- O **agente nunca lê o valor** de um segredo (camadas 1–4 garantem);
- o agente escreve `process.env.DATABASE_URL` sem nunca ver o valor;
- o **engine injeta os segredos como variáveis de ambiente no processo do teste** na hora de rodar — único consumidor legítimo, nada sai da máquina.

### 7.4 Recon com nossos modelos — zero-conteúdo

- Nossos modelos recebem **só estrutura derivada** (árvore de arquivos, config keys sem valores, comandos) — **nunca corpo de arquivo**.
- A Secrets Firewall + specread valem em todos os caminhos de consumo.

---

## 8. Análise inicial de projeto (recon)

### Fase piloto — Recon MVP (determinístico)
- Scanner de **árvore de arquivos, scripts de teste/lint, comandos, estrutura**.
- Gera **rascunho** de `PROJECT PROFILE` + `PROJECT RULES` (rotulado `hypothesis` — NÃO é verdade absoluta).

### Fase pós-piloto — Recon full (nossos modelos)
- **6 agentes paralelos** (mesmo padrão do review):
  - `recon-stack` → linguagem, framework, toolchain, comando real de teste, lint
  - `recon-architecture` → camadas/pattern, direção de deps, entry points
  - `recon-tests` → runner, coverage, fixtures, como agrupar provas
  - `recon-conventions` → naming, file placement, formato
  - `recon-docs` → convenção de docs (alimenta sugestão de preset)
  - `recon-compliance` → áreas sensíveis/LGPD e presença de credenciais (só caminhos, nunca conteúdo)
- **Extração zero-conteúdo** (árvore, config keys sem valores, comandos).

### Saída padronizada (nosso schema, versionada)
```
PROJECT PROFILE   (nosso schema)
PROJECT RULES     (constituição/project estendida com scans mecânicos)
ARTIFACT MAPPING  (sugestão de preset p/ revisão)
AGENT CONTEXT     (base de prompt para todo build local)
```

### Fluxo e ciclo de vida
1. Gerado na ativação do projeto → 2. **admin da house revisa uma vez** → 3. ativa → 4. editável → 5. re-rodável (`specs reanalyze`).
- **Loop de calibração**: após cada feature **aprovada**, o engine faz **mineração determinística** do diff aprovado (já processado localmente) e **propõe** o refinamento das project rules (estrutura de erros, DTOs, módulos) — sempre como sugestão aceita pelo admin. O profile melhora com o uso, mantendo zero-conteúdo nos nossos modelos.

---

## 9. Personalização por empresa/projeto

| Config | Escopo | Função |
|---|---|---|
| **specread** | Projeto | Lista EXATA do que é consumível por qualquer agente; fail-closed; segredos bloqueados no engine |
| Estado mecânico | Workspace | Limpo (padrão) ou `.spec/` commitado (git-native, auditável) |
| Preset de artefato | Projeto | A. Repo limpo · B. Single MD · C. Spec completa commitada |
| Project rules / constituição | Projeto | Scans gerados (arquitetura, estrutura, naming, lint real) que bloqueiam desvio, além da base LGPD |

---

## 10. Pipeline de construção (núcleo)

```
F0 spec      → ticket + F0 one-shot (AC scoring, inferido/confirmar, estacionar)
F1 tests     → TESTES ANTES (test-strategy level por tipo) + prova por AC
F2 implement → implementar até proof passar (veredito mecânico)
F3 docs      → docs citando cada AC (respeitando o preset de artefato)
F4 review    → 6 subagentes review-* + triage + peer review humano
F5 commit    → aprovação → COMMIT ÚNICO + merge gated
```

### Loop de correção (limitado)

- **Teto de iterações configurável** (default 3) antes de escalar ao humano.
- Ao atingir o limite → estado **`NEEDS_HUMAN`** (não `FAILED` genérico) com **stall report estruturado**: qual AC falhou, comando de teste + saída, achado dos 6 subagentes não resolvido, iterações tentadas — visível na review desk (sem caçar log).
- **Escalada de intenção**: AC ambíguo (não o código) → **reabre o F0** para dev/PM editar o AC; não re-tenta no escuro.

### Test-strategy levels (H1 — a validar no M1-biz)

- **Business rule** → TDD estrito (testes antes, red→green).
- **UI / protótipo** → verificação (suite + checks), com gate flexível.
- Mecanismo estruturado no engine; default calibrado com as houses.

---

## 11. Guardrails mecânicos (assistido absoluto)

1. **Nunca merge automático** — dev aprova sempre (nem trivial).
2. **Nunca pula revisão** — peer review obrigatório.
3. **Teste pulado não conta** (strict-skip).
4. **AC sem prova não fecha** — mapeamento obrigatório.
5. **A-/Q- abertas bloqueiam** (F0 resolve antes).
6. **Constituição / project rules violadas bloqueiam** (scans executáveis, base LGPD).
7. **Escopo fechado** — mudanças só na worktree da tarefa.
8. **Nada toca main/prod** — merge só pelo gate.
9. **Secrets Firewall + specread** como base de qualquer consumo (fail-closed).

---

## 12. Máquina de estados da feature (Modo 2)

```
AVAILABLE → CLAIMED → F0_PENDING ⇄ READY → BUILDING → AWAITING_REVIEW
→ REVIEWING → CHANGES_REQUESTED → BUILDING (loop ≤ N) | APPROVED → DONE

STALLED        — F0 vago sem resposta (dev decide: estacionar/agendar PM/autorizar)
NEEDS_HUMAN    — teto do loop atingido (stall report estruturado)
FAILED         — erro/merge conflict (dev resolve manual, retoma)
re-claim       — dev caiu no meio → task volta p/ AVAILABLE (estado retomável)
```

---

## 13. Roadmap de engenharia

### M0-eng — Core engine + CLI + build (base)

**Objetivo**: motor TS reutilizável, binário nativo, contrato de comportamento verde.

**Work packages**
1. **Monorepo TS** (pnpm/turbo, TS strict, vitest): `specs-engine`, `specs-cli`, `specs-shared`, `specs-agent-drivers`, `specs-board-adapters`, `specs-backend` (scaffold), `specs-desktop` (scaffold).
2. **specs-engine**
   - Estado TSV (criteria/trace/assumptions/state/reviews/phase) — parse/serialize/validate.
   - FSM da feature + eventos.
   - Gates por fase (ordem forçada) + proof runner (strict-skip, exit code).
   - Worktree mgmt (create/clean/branch/reclaim).
   - Constitution scan (base LGPD) + reconcile (drift).
   - **specread**: parsing, enforce fail-closed, dados para o painel.
   - **Secrets Firewall**: allowlist imutável, scrubber, hash-verify, isolamento.
   - **Loop de correção**: teto, stall report, escalada de intenção.
   - **Test-strategy levels** (TDD estrito / verificação).
   - F0 primitives (AC scoring, inferido/confirmar, one-shot batching, estacionar).
   - Interfaces `AgentDriver` e `BoardAdapter`.
3. **specs-cli**: subcomandos, `specs serve` (web UI local), launcher `/specs develop`.
4. **Build**: matriz Bun compile (win/mac/linux) + instalador básico + publicar npm (binários por plataforma).
5. **Testes**: portar smoke tests do sistema atual como **contrato de comportamento** + unit de specread/firewall/loop.

**Exit gate**: `pnpm test` verde · binários de 3 plataformas · testes de falha (fail-closed) passando.

---

### M1-eng — Desktop app: spec workspace + Modo 1 completo

**Objetivo**: o dev individual usa o produto ponta a ponta, sozinho, com rigor na especificação.

**Work packages**
1. Shell desktop (Tauri): engine embutido, autoupdate, setup inicial.
2. Spec workspace guiado: wizard por tipo, templates, **validação de AC ao vivo**, geração `.spec/` schema-validado, **spec lint**, seleção de test-strategy level.
3. Proof visibility: spec health, % ACs provadas, trace clicável (AC↔teste↔sha), diff view.
4. Modo 1 local completo: driver opencode, build na máquina, commit gated local, painel specread + transparência ao vivo.
5. Power-path `/specs develop` via launcher → mesmo engine.

**Exit gate**: um dev individual instala (`.exe` ou npm), especifica, constrói, vê proof e fecha — sem backend.

---

### M2-eng — Backend control-plane + Loop Modo 2 (piloto-crítico)

> Escopo mínimo para chegar ao M1-biz (design partners). O "avançado" fica para o M2.5.

**Work packages**
1. **Backend control-plane** (TS/Node):
   - Receiver de webhooks (board) · fila `AVAILABLE` · `CLAIMED`.
   - F0 relay one-shot (pergunta consolidada no ticket + polling de resposta).
   - Assignments + **peer review básico** (revisor separado, approve/request).
   - Estado/metadata (Postgres) · auth/seats.
   - **Delivery summary básico** → comentário no board.
2. **BoardAdapter #1** (provedor definido no M1-biz; default de validação = GitHub Issues).
3. **Recon MVP determinístico**: árvore, scripts, comandos → rascunho de profile + project rules (rotulado `hypothesis`, revisável).
4. **Integração desktop ↔ backend**: fila na UI, assumir, minhas tasks, review desk.

**Exit gate**: com um design partner, o loop completo "PM libera → dev assume → constrói → peer review → fecha → delivery summary no board" roda ponta a ponta.

---

### M2.5-eng — Profundidade (pós-piloto, sob demanda das houses)

**Work packages**
1. **Recon full**: 6 agentes paralelos, nossos modelos, extração zero-conteúdo, saída no nosso schema + loop de calibração.
2. **Soft cap avançado** configurável por house.
3. **Extensão VS Code companion** (fila/review/aprovar embutidos).
4. **Delivery summary avançado** (statistics, anexos, multi-feature).

**Exit gate**: houses usando recursos avançados · extensão publicada · recon full operando com revisão do admin.

---

## 14. Roadmap de negócio

### M1-biz — Validação (3–5 software houses BR)

**Atividades**
- Onboarding de 3–5 houses, LOI, escolha do **board provedor**, demos do loop.
- Medição das hipóteses.

**Hipóteses a validar**
- **H1** — test-strategy levels: TDD estrito p/ negócio, verificação p/ UI/protótipo (calibrar com as houses).
- **H2** — lead time ("pronto pra dev"→merge sem retrabalho) e custo de tokens caem — **medido pelo trace do próprio produto**.
- **H3** — formato de cobrança (per-runner ativo vs. workspace) **+ trial→contrato anual**.

**Métricas**: taxa trial→contrato, satisfação dos 3 papéis (PM/designer/dev), lead time, retrabalho.

**Gate continuar**: vontade real de assinar (LOI), não só de usar.

---

### M2-biz — Receita recorrente

- Tier Pro live, pipeline de conversão trial→contrato (ACV mínimo), **3–5 houses pagantes**.
- **Gate**: receita recorrente no mês 6 (alvo ≥ $100k ARR no Y2).

---

### M3-biz — Escalar ou não

- **Gate**: com prova (receita + conversão) → **seed** ($500k–1M) para dev-rel/internacional; sem prova → **bootstrap** ou parada (custo até M1 ≈ 0).

---

## 15. Monetização

| Camada | Custo |
|---|---|
| **Modo 1** | **Grátis para sempre** — distribuição bottom-up |
| **Trial Pro** | **30 dias no workspace**, full-features, sem cartão |
| **Pro** | **Por dev/executor ativo + fee de workspace** (PM/designer grátis) |
| **Enterprise** (depois) | Custom: SSO, multi-board, prioridade |

**Mecânica de conversão**: no fim do trial, o gate **não é uso** — é **fechar contrato** (pacote mínimo Pro anual com N devs/executores + **ACV mínimo**). Métrica central = **taxa trial→contrato anual**.

Promessas: **headline = garantia mecânica** (spec + testes + docs + trace + review + constituição + prova). Velocidade/retrabalho = resultado **medido** (trace), não prometido.

---

## 16. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Conversão trial→contrato fraca | Trial mostra delivery summary real; H3 valida formato; ACV mínimo definido |
| Gargalo de review (features paralelas) | Trigger pull-based + teto de iterações + stall report + triage por risco |
| Convenções profundas não detectadas (recon zero-conteúdo) | Rótulo `hypothesis` + revisão humana + loop de calibração pós-aprovação |
| Marketplace / instalação | 3 opções (`.exe`/npm/ext) — primary sem marketplace |
| Ambiente local inconsistente | Capability check + estado retomável (re-claim) + worktree única por feature |
| LGPD / vazamento de segredos | Secrets Firewall + specread + recon zero-conteúdo + engine fail-closed |
| Dependência do opencode | Abstração `AgentDriver` (cross-agent) |

---

## 17. Definição de "está funcionando" (métricas)

**Produto**
- Features entregues com proof / semana
- Lead time ("pronto pra dev" → merge aprovado sem retrabalho)
- Retrabalho (features que pedem 2ª rodada humana)
- Custo de tokens / feature
- Taxa de conversão free (Modo 1) → time (Modo 2)

**Negócio**
- MAU free (distribuição)
- **Taxa trial→contrato anual (%)**
- ARR · churn · ACV médio

---

## 18. Fora de escopo agora (adiado)

- Runner headless (auto-assume) — evolução futura
- TUI
- Tipos de task docs/infra no Modo 2 (Modo 2 = nova feature + bugfix)
- Mais agentes (Claude Code, Cursor) e mais boards
- Segunda onda LGPD / empresas reguladas
- Tier Enterprise
- Outros package managers (brew/winget/apt)

---

## 19. Financeiro (alvo)

| Período | Meta | Base |
|---|---|---|
| Y1 | ≈ $0 de receita | Tração, design partners, MAU |
| Y2 | **≥ $100k ARR** | Contratos anuais com ACV saudável (não "uso de trial") |
| Y3 | **$600k+ ARR** | Escala BR + expansão |
| Gate | Seed vs. bootstrap | Prova > promessa |

Infra barata (control-plane) = margens favoráveis.

---

*Documento v1 — consolidado a partir do processo de alinhamento. Próximo passo de execução: M0-eng.*