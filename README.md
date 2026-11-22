# Specs — features com prova mecânica

Construção de features com rigor técnico e veredito da máquina: cada critério de
aceite tem um teste que passou, e "pronto" é exit code, não frase. Monorepo
TypeScript com CLI, workspace web, control-plane (Modo 2) e integrações com
agentes — tudo girando em torno de um fluxo **spec-anchored** em que a spec e o
código se alinham por gates mecânicos o tempo todo.

---

## O que já funciona

- **CLI** — `specs init / new / status / gate / prove / proof / reconcile / constitution / recon / serve`
  (`cli`), com pipeline TDD (spec → tests → implement → docs →
  review → commit) e veredito mecânico via TSV (`criteria.reg`, `trace.tsv`,
  `phase.tsv`).
- **Spec workspace web UI** — `specs serve` sobe uma interface local
  (localhost) para visualizar o workspace `.spec/`.
- **Control-plane Modo 2** — `backend` expõe uma API HTTP + orquestrador
  para gerenciar features de forma centralizada.
- **Drivers de agente** — `@specs/agent-drivers` (opencode/claude) conectam o
  fluxo aos agentes de código.
- **Adapters de board** — `@specs/board-adapters` com github-issues e mock.
- **Recon (determinístico)** — varre o projeto e extrai stack/arquitetura/testes/
  convenções/docs/compliance sem conteúdo (`@specs/engine`).
- **Recon pipeline full com ModelClient** — pipeline de 6 agentes especializados
  que gera uma hipótese de perfil do projeto para validação humana.
- **Scaffolds** — desktop (Tauri) e extensão VS Code já esboçados.

## Como executar

```bash
pnpm install               # instala o monorepo (pnpm via corepack)
pnpm build                 # compila todos os pacotes (turbo)
pnpm test                  # roda os testes (vitest)
pnpm typecheck             # typecheck em todos os pacotes
pnpm build:binary          # gera o binário nativo via Bun (build/bin/specs)
```

Depois de buildar:

```bash
specs serve                # web UI local (spec workspace)
specs recon                # recon determinístico + pipeline full (ModelClient)
SPECS_BOARD=mock pnpm --filter @specs/backend start   # demo do control-plane Modo 2
```

## Fluxo em um livreto

```bash
specs init                                   # cria .spec/ com constituição
specs new "Inscrição de alunos"              # F-001-inscricao-de-alunos
specs gate F-001 spec                        # spec + critérios + A-/Q- resolvidas
specs gate F-001 tests                       # testes ANTES do código (TDD estrito)
specs prove F-001 AC-001 "<cmd>" T-SPEC      # registra a prova do critério
specs gate F-001 implement                   # implementa até a proof passar
specs proof F-001                            # veredito mecânico: exit code, não frase
```

## Roadmap (restante)

- **Desktop app Tauri** — empacotar o workspace web como app nativo.
- **Extensão VS Code** — completar o scaffold existente (`extension`).
- **M1-biz / M2-biz** — design partners e caminho trial → contrato para o
  control-plane (Modo 2).