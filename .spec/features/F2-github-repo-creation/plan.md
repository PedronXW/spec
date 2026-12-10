# F2 — Plano

Tarefas (na worktree única da spec):

- T-CREATE — `GitHubGitProvider.create_repository()` + service `create_project` aceita `create_repo` (AC-001, AC-002, AC-004)
- T-CONFIG — ProjectConfig ganha repo_private/repo_name/repo_description; GET/PUT config (AC-003)
- T-FRONT — tela de criação de projeto com opção "Criar repositório (privado)" (AC-005)

Dependências: T-CREATE → T-CONFIG → T-FRONT.
Paralelismo: nenhum (sequencial).