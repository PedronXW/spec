# S009 — GitHub PR + git_ops

## Histórias de usuário
- U-001 — **Como** um member, **quero** que, após `verified`, a esteira **abra um PR no GitHub** com branch própria, commit da mudança (implementação + testes) e descrição com o que/porquê, **para** que o resultado fique disponível para revisão humana.
- U-002 — **Como** um dev, **quero** que o nó `pr` registre a URL do PR e a branch na demanda (estado `pr_ready`), **para** rastrear.
- U-003 — **Como** um dev, **quero** que o git_ops seja **abstraído** (interface + provider local para testes, GitHub provider para produção), **para** testar sem credenciais reais.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-003] `app/runner/git_ops.py` expõe `GitProvider` (ABC: `commit_and_push`, `open_pr`) com `LocalGitProvider` (repo git local de teste) e `GitHubGitProvider` (PyGithub).
- AC-002 — [U-001] Nó `pr` (após `verify` bem-sucedido) cria branch, commit da implementação+testes e abre PR via provider; persiste `pr` (branch, url) na demanda.
- AC-003 — [U-002] Demanda avança para `pr_ready` com `pr.url` e `pr.branch`; `status_history` registra.
- AC-004 — [U-001] Descrição do PR contém título, ACs e plano da demanda (o que/porquê).
- AC-005 — [U-002] Se `verify` falhou (`verified_failed`), o nó `pr` não abre PR (demanda permanece `verified_failed`).

## Suposições
- A-001 — `GitHubGitProvider` usa PyGithub com token do settings (`github_token`); em testes usa `LocalGitProvider` (cria branch/commit em um repo git local de teste, sem rede). — confirmada
- A-002 — Nó `pr` injeta o provider via factory (settings `github_provider`: `local`|`github`); default em testes `local`. — confirmada
- A-003 — O repo-alvo do LocalGitProvider é o mesmo `target_repo` de teste (repo git real) — a implementação/testes são escritos nele via sandbox/git antes do commit. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: nesta spec, a implementação/testes gerados são aplicados ao repo-alvo (checkout) e commitados na branch; a execução real de pytest no repo é fase futura. — confirmada