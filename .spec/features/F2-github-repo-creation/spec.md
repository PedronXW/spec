# F2 — Criação de repositório GitHub + projetos privados

## Histórias de usuário
- U-001 — **Como** um owner/admin, **quero** criar um repositório GitHub **direto na plataforma** ao registrar um projeto (sem sair do painel), **para** centralizar a configuração.
- U-002 — **Como** um owner/admin, **quero** que os repositórios/projetos criados sejam **privados por padrão**, **para** não expor o código.
- U-003 — **Como** um owner/admin, **quero** configurar o repositório do projeto (nome, descrição, visibilidade) na plataforma, **para** controlar a criação sem ferramentas externas.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001/2] `POST /projects` aceita `create_repo: {name, description?, private?}`; quando presente, o backend **cria o repositório no GitHub** (via `GitHubGitProvider.create_repository`) e usa a URL resultante como `repo_url` do projeto.
- AC-002 — [U-002] O repositório criado é **privado por default** (`private=true`) quando `private` não é informado; `github_repos_private` em Settings controla o default.
- AC-003 — [U-003] `GET/PUT /projects/{id}/config` expõe/atualiza `repo_private` (visibilidade) e `repo_name`/`repo_description` persistidos no ProjectConfig.
- AC-004 — [U-001] Criar repo sem token do GitHub configurado (ou provider `local`) → erro `400` com mensagem clara.
- AC-005 — [U-003] A tela de criação de projeto no frontend oferece a opção "Criar novo repositório (privado)" com campos nome/descrição; ao usá-la, não exige `repo_url`.

## Suposições
- A-001 — Criação de repositório usa a API do GitHub (`POST /user/repos` ou org), com o token do settings (`github_token`); requer `github_provider=github`. — confirmada
- A-002 — `create_repo` não roda scan automaticamente; o usuário dispara o scan depois (como hoje). — confirmada
- A-003 — `repo_private` fica no `ProjectConfig` (JSON) e é usado como default ao criar; repositórios já existentes não são alterados. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: a criação aceita `name` (slug) e gera URL `https://github.com/<owner>/<name>`; owner extraído do token. — confirmada