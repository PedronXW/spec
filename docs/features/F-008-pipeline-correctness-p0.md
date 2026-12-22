# F-008 — Pipeline correctness P0

## AC-001 — Contexto do repo no implement
- `app/projects/context.py` monta árvore + trechos de arquivos de texto do repo-alvo,
  com limites `max_files`/`max_chars`, ignorando `.git`, binários e diretórios de build.
- Reutiliza `scanner._validate_repo_url` (rejeita `ext::`, `file://`, `-...` e paths
  locais fora do allowlist) e `GIT_TERMINAL_PROMPT=0`.
- `implement.py` obtém o `repo_url` do projeto e injeta `<repo_context>` no prompt.
- Falha de clone/leitura é best-effort: retorna string vazia e a demanda segue.

## AC-002 — Ambiente de teste isolado
- `verify._prepare_venv` cria `.venv` com `--system-site-packages`, verifica
  `import pytest` e usa marcador `.dp-ready` para reuso dentro do verify.
- `pip install -e .` do repo-alvo só roda quando `VERIFY_INSTALL_TARGET=true`
  (default `false`, evita executar build backend de repo não confiável no host).
- Falha na preparação cai no interpretador atual e registra o fallback no detalhe.
- `_run_pytest` usa o Python da venv quando disponível; o fallback usa o
  interpretador atual. A preparação é feita uma vez por verify, não por AC.

## AC-003 — GITHUB_API_URL
- `GitHubGitProvider._client` passa `base_url=settings.github_api_url` ao PyGithub.
- Extração de `owner/repo` e parsing de PR aceitam GitHub e GHE.

## AC-004 — Refresh token
- `AuthService.refresh` valida `type == "refresh"`, exige `exp`/`sub` e carrega o usuário.
- Tokens incluem `jti` (rotação observável); access token, inválido, expirado ou
  usuário inexistente → 401.
- `POST /auth/refresh` responde 200 com `AuthResponse`.
- Limitação: rotação/revogação com estado no servidor ainda não implementada.

## AC-005 — Modelo/temperatura por ReviewType
- `_selected_review_types` inclui `model` e `temperature`.
- `_run_review` copia o settings global e sobrescreve `llm_model` quando definido,
  passando `temperature` ao `LLMService`.
- `LLMService` usa a temperatura configurada (default 0).

## Testes
- `tests/test_repo_context.py`, `tests/test_target_venv.py`,
  `tests/test_github_api_url.py`, `tests/test_auth_refresh.py`,
  `tests/test_review_model_config.py`.

## Limitações
- O contexto do repo é textual e limitado; binários e arquivos grandes são ignorados.
- A venv não é persistida entre demandas; a instalação do alvo é opt-in e depende de rede.
- Refresh tokens são stateless (sem revogação/rotação no servidor).
