# Histórico da Conversa — Como chegamos às definições atuais

> Documento de registro do processo de alinhamento (produto + negócio + arquitetura) que originou o
> `SPECS-PLAN.md`. Relato cronológico dos pontos discutidos, das decisões e dos **porquês** de cada uma.

---

## 0. Ponto de partida

O projeto já existia: uma aplicação bash (`bin/specs` + `lib/`) chamada **specs** — fluxo **spec-anchored** para o opencode, com **veredito mecânico** (exit code do test runner) como definição de "pronto". Features: estado em til TSV, worktrees, locks por escrita concorrente, gates de fase forçados, review com 6 subagentes, constituição executável (preset LGPD/educação), lições ancoradas, smoke tests provando o pipeline.

**Primeira avaliação honesta** (feita no início da conversa):
- **Pontos fortes**: tese de "pronto = exit code, não frase" (antídoto ao *hallucinated done*); separação legível vs. mecânico; concorrência tratada de verdade (flock/mkdir); gates com ordem forçada; smoke tests reais; zero dependências.
- **Fraquezas**: o "veredito da máquina" tem um elo de confiança (o agente mapeia AC↔teste e auto-atesta o deep review); TSV puro é frágil; strict-skip é heurístico; `install.sh` muta config global; dois fluxos coexistindo (pipeline sequencial + modo avançado por tarefa).

---

## 1. Exploração da viabilidade comercial (primeira rodada)

Pergunta: *"transformar isso em um produto comercialmente viável?"*

**Análise feita**:
- O problema real de empresas é confiança em agentes de código ("fará mais código, mais falhas?").
- O ativo vendável não é o "workflow", é o **layer de prova/evidência** ("AI features with receipts").
- Bloqueios comerciais identificados: buraco de confiança (prova não reproduzível por terceiros), acoplamento ao opencode, zero colaboração de time, sem evidência contínua, zero recursos enterprise.
- Três rotas: (A) OSS + SaaS de evidência; (B) produto de compliance/governança enterprise; (C) pivot p/ serviço de verificação.

**Primeiras respostas do usuário**: ainda avaliando; não sabia o comprador; queria só o plano. → Decidimos uma **validação barata** (gates G0/G1 com critério de morte).

---

## 2. A virada da visão: de "tool" para "app estilo Claude Code"

O usuário revelou a visão: **uma aplicação como o Claude Code, instalável, usável via VS Code, que habilita códigos/processos, expandível a todo tipo de coder (claude, opencode, cursor) e depois automação de features via task-managers**.

Reframe proposto e aceito: isso não é uma "spec tool" — é um **governor local de agentes de código** cujo diferencial é a **camada de prova mecânica** aplicada a qualquer agente ("traga seu próprio agente, o specs garante a prova").

**Decisões técnicas iniciais**: core em **TypeScript** (Rota A), primeiro driver = opencode, começar por um **governor CLI**.

---

## 3. "Business first": o comprador e o gancho

O usuário colocou freios: *"primeiro negócio, depois stack"*. Levantamos as tensões centrais:

**Tensão 1 — comprador**: tool individual (bottom-up, não paga) vs. governança para org (top-down, paga). Resolução: **bottom-up → empresa** (dev adota grátis, org paga quando o time escala — modelo PLG, como Postgres/opencode).

**Tensão 2 — gancho real**: 
- Não é "ser um agente melhor" (perde para Cursor/Claude Code por distribuição).
- Não é "gate", é o **outcome**: *"conecte o board, a feature é construída E provada."*
- Conclusão: **task-manager = gancho visível; governança/prova = o que é pago**.

**Defesa sobre posicionamento**: o usuário argumentou que o specs não "verifica código" — **constrói features com rigor**. Correção essencial: **não jogar fora a verificação** — ela é o moat. A diferença real vs. linters é **prova intrínseca à construção** ("verify-while-you-build"), e a promessa de produtividade vira **medição** (o specs consegue mostrar o que entrega).

---

## 4. A descoberta-chave: o loop produto→código

O usuário refinou a tese central:

> *"Time de produto constrói a tarefa (o quê, o porquê, as ACs) no task-manager; quando pronto, é automaticamente desenvolvido; cai para um dev fazer code-review."*

Avaliação: **essa é a tese mais forte** — fecha o loop produto→código, o comprador passa a ser o time de produto (não só o dev), e diferencia contra tudo que é dev-facing.

**Decisões derivadas**:
- **Autonomia**: assistido — máquina gera o diff, dev revisa, nunca merge automático.
- **ACs testáveis**: F0 interativo — o agente pergunta ao PM até ficar testável (via board).
- **Design no contexto**: anexos/links (Figma) no ticket desde o MVP.
- **Worktree por tarefa = padrão** (não mais "modo avançado").

**Implicação comercial**: o "recibo" deixa de ser artefato de auditoria e reaparece como **sinal de qualidade que a software house mostra ao cliente** (delivery summary).

---

## 5. Estrutura de startup + modelo de receita

Estrutura de startup fechada: **seed só após validação**, **GTM Brasil primeiro (LGPD)**, board provedor adiado, **tese = protocolo para código de IA**.

**Projeções financeiras (honestas) apresentadas**:
- Cenário conservador (solo): Y2 ~$50–60k ARR, Y3 ~$150–200k ARR.
- Cenário base (validado): Y2 ~$150k ARR, Y3 ~$600–700k ARR.
- Agressivo (categoria vence): Y2 $500k–1M, Y3 $3–5M.
- **Ponto-chave**: custo operacional baixo porque o backend é **control-plane** (só metadata); o risco real é **conversão free→pago e distribuição**.

---

## 6. Virada comercial: foco em software houses

Usuário decidiu focar **software houses** como alvo primário (não reguladas):
- **Por quê funcionou**: dor de entrega direta (decisor sente o problema), volume (multi-projetos, multi-repos = onde o specs escala), e a **prova vira ferramenta de venda da house para seu cliente** (ganhar e reter clientes).
- **Nuances aceitas**: repo é do cliente final (multi-projeto por conta), churn por ciclo de projeto, sensibilidade a preço.
- **Design partner**: 3–5 software houses BR.
- Incluímos o **delivery summary** como recurso padrão do Modo 2 (arma comercial do comprador).

---

## 7. Arquitetura: a dança da distribuição e do backend

Várias idas e vindas com decisões finais:

1. **No-backend, glue local** (primeira ideia) → percebido como polling ruim, setup no contratante, sem margem de evolução.
2. **Backend de orquestração** → aceito: webhooks, estado central, zero setup do contratante.
3. **Custo de segurança**: o "no-backend" era o argumento LGPD ("dados nunca saem"). Resolvido pela separação **control plane (backend, nunca vê código) / data plane (git da empresa)** — o backend só dá comandos, o código fica sempre no git da org.
4. **Stack**: TypeScript/Node monorepo (compartilha tipos; o executa nada de código complicado é na borda).

---

## 8. Trigger e autonomia: do automático ao pull pelo dev

- Inicial: backend agendava para um runner automaticamente (auto-start no release).
- **Revisão crítica**: isso empilharia 4–5 features quase prontas no dev → gargalo migra para review.
- **Decisão final**: **pull-based, dev-initiated** — a task aparece `AVAILABLE` na extensão/app (título, ACs, design, prioridade), o **dev clica "assumir e iniciar"**; nada roda sem ação humana.
- **Pacing = auto-gerido** pelo dev; soft cap configurável; runner headless **fora do MVP** (explicado e aprovado).

**Decisões auxiliares**: **peer review** (revisor separado, além do construtor) e **soft cap configurável** de tasks ativas.

---

## 9. A superfície de UI: do marketplace ao desktop + extensão

- Extensão VS Code → problema de **tempo de publicação no marketplace**. Procuramos alternativas (web UI local, TUI, CLI-first).
- Explorado **instância self-hosted por workspace** (máquina da empresa) → usuário refutou: **é atrito instalar no computador do dev** (técnico, já instala ferramentas) do que operar máquina de empresa (servidor, VPN, sem dono). Aceito.
- Decisão intermediária: binário no PC do dev com **web UI local**.
- Usuário finalizou: **desktop app + extensão VS Code**, ambas **só informação/controle** — o desenvolvimento **sempre na ferramenta preferida do dev** (não somos editor).

**Distribuição (evolução final)**: inicialmente "só .exe", depois **3 opções**: `.exe` (primary), **npm** (CLI + `specs serve` + `/specs develop`), **extensão VS Code** — um engine, três empacotamentos.

---

## 10. "Mais rigor": o workspace de especificação

Usuário: *"precisamos de algo mais do que um comando"*. Decisão: o **desktop app é o lugar onde a spec nasce com rigor**:
- **Spec authoring guiada** (wizard, templates por tipo, validação de AC ao vivo, `.spec/` schema-validado)
- **Rigor mecânico na criação** (spec lint, test-strategy level, drift contínuo)
- **Visibilidade de prova** (spec health, % ACs provadas, trace clicável)
- Válido para **Modo 1 e Modo 2**.

Roadmap reesequenciado: desktop app sobe para o M1-eng (o workspace é o produto de verdade).

---

## 11. Padronização por empresa: o problema da adoção

Questão crítica de software houses (múltiplos clientes com convenções distintas): **o cliente pode não querer um `.spec/` imposto no repo**.

**Decisões**:
- O **estado mecânico** pode viver em configuração por workspace (limpo no repo) ou `.spec/` commitado.
- **Presets de artefato** por projeto: A. repo limpo (só delivery no board) · B. single MD · C. spec completa commitada.
- **Convenções de arquitetura/estrutura**: em vez de arquivo manual → **análise inicial automática** do projeto (o usuário propôs e é melhor). O specs **lê o projeto e aprende** stack, arquitetura, scripts, comandos de teste reais.

**Recon como infraestrutura NOSSA**: padronizado no **nosso schema**, executado por **equipe de agentes especializados** (mesmo padrão do review), idealmente com **nossos modelos**.

---

## 12. Segurança: a fronteira de segredos e o specread

**Problema**: credenciais (.env etc.) são comuns em projetos; **não podemos nunca consumi-las** — nem acidentalmente.

**Evolução da garantia**:
1. Blacklist de caminhos + redaction → insuficiente ("redactar exige ler").
2. **Secrets Firewall** em 4 camadas determinísticas no engine:
   - allowlist de segurança **imutável** (`.env*`, keys, pem nunca são abertos)
   - scrubber determinístico no edge (`KEY=VALUE`, JWT, alta-entropia → `[REDACTED]`)
   - verificação por hash **fail-closed** (prova ausência real de valores antes de usar)
   - isolamento em **worktree limpa** (arquivos locais não existem no ambiente de build)
3. **specread (manifesto de leitura)** — o usuário propôs inverter: não é "o que é ignorado", é **"exatamente o que é consumido"**. Allowlist é garantia; blacklist é esperança. Fora da lista ⇒ nunca lido. Usuário pode **remover** do envelope (encolher) no painel ao vivo do app; segredos são bloqueados no engine (nem o usuário re-inclui).
4. **Testes com segredos (nuance)**: agente nunca lê o valor; o **engine injeta via env no processo do teste** (único consumidor legítimo).

**Recon zero-conteúdo**: nossos modelos recebem só estrutura derivada (árvore, config keys, comandos), nunca corpo de arquivo — garantia absoluta para a análise.

---

## 13. Pontos de atenção e correção final (4 ajustes)

Analises sutil de consistência → 4 ajustes incorporados ao plano:

1. **Recon vs. convenções profundas**: zero-conteúdo pega stack/estrutura/scripts, mas não padrões profundos (erros, DTOs, módulos). → Recon rotulado como **"rascunho de hipóteses"** (não verdade absoluta) + **loop de calibração**: a cada feature aprovada, o engine **mina deterministicamente o diff aprovado** e propõe refinamento de project rules (sempre sugestão ao admin) — o profile melhora com o uso, mantendo zero-conteúdo.
2. **Loop de correção** podia queimar tokens infinitos. → **teto configurável** (default 3) + estado **`NEEDS_HUMAN`** com **stall report estruturado** (qual AC/comando/achado falhou) + **escalada de intenção** (se AC ambíguo, reabre F0; não re-tenta às cegas).
3. **M2-eng denso demais** → dividido: **M2-eng enxuto** (piloto-crítico: backend core, recon MVP determinístico, board adapter #1, delivery summary básico, peer review básico) e **M2.5-eng** (recon full, soft cap avançado, extensão VS Code, delivery avançado).
4. **Trial "uso" ≠ receita** → mecânica de conversão = **contrato anual + ACV mínimo**; métrica = taxa trial→contrato; gate M2-biz = 3–5 houses **pagando**, não "usando trial".

---

## 14. Consolidação final

Documentos gerados:
- **`development-plan/initial-project/SPECS-PLAN.md`** — o plano de execução completo e estruturado (fonte de verdade para implementação).
- Este **histórico**: o registro de como chegamos lá.

Decisões finais em um slide mental:

| Eixo | Definição |
|---|---|
| Produto | Construção de features com rigor + prova mecânica; painel de controle, não editor |
| Modos | Modo 1 free (dev individual) / Modo 2 pago (time via board) |
| Trigger | Pull-based, dev assume e inicia |
| Review | Peer review separado; teto + stall report |
| Superfícies | Desktop `.exe` · npm (CLI + `specs serve`) · extensão VS Code |
| Segurança | Secrets Firewall + specread (fail-closed) + recon zero-conteúdo |
| Recon | MVP determinístico → full (6 agentes, nossos modelos) + calibração |
| Personalização | Estado por workspace · presets por projeto · project rules |
| Recorrência | Trial 30d → contrato anual + ACV mínimo |
| Mercado | Software houses BR primeiro; LGPD/reguladas como 2ª onda |
| Capital | Seed só após validação (design partners + LOI) |
| Financeiro | Y1 ≈ $0 · Y2 ≥ $100k ARR · Y3 $600k+ · gate seed vs. bootstrap |

---

*Registro do processo de alinhamento produto/negócio/arquitetura. Acompanha o `SPECS-PLAN.md`.*