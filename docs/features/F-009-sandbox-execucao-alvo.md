# F-009 — Sandbox de execução do alvo

## AC-001 — DockerSandboxProvider
- `app/runner/sandbox.py` adiciona `DockerSandboxProvider`, que roda o comando de testes
  no `SANDBOX_IMAGE` com o workdir compartilhado.
- O comando é executado via `sh -c` (script real), com caminhos validados/quotados.
- Isolamento: `detach`, remoção manual, `cap_drop=ALL`, `no-new-privileges`,
  `pids_limit=256`, `mem_limit=2g`, rede bridge (necessária para `pip`).
- `wait(timeout=SANDBOX_TIMEOUT)` limita a execução; saída/exit são retornados.
- Timeout e exit != 0 são **falhas de teste**, não erros de infraestrutura.
- Docker-outside-of-Docker: com `SANDBOX_VOLUMES_FROM`, o container usa o volume
  `/sandbox` compartilhado com o worker (`working_dir` no mesmo caminho).

## AC-002 — Uso no verify
- Com `SANDBOX_PROVIDER=docker`, `verify` executa o pytest dentro do container,
  instalando `pytest` e, quando houver `pyproject.toml`/`setup.py`, tentando
  `pip install .` no próprio container.
- Falha de infraestrutura Docker: **fail-closed** por padrão. O fallback local
  (venv) só roda com `SANDBOX_FALLBACK_LOCAL=true` e registra
  `docker fallback: ...` no `test_results[].detail`.
- O ambiente do fallback local é sanitizado (sem `JWT_SECRET`, `GITHUB_TOKEN`,
  `DATABASE_URL`, chaves Langfuse etc.).
- O default continua `local`.

## AC-003 — Compose e documentação
- O socket Docker fica num **override opcional** `docker-compose.sandbox.yaml`
  (o Compose padrão não expõe o socket).
- Uso: `docker compose -f docker-compose.yaml -f docker-compose.sandbox.yaml up -d worker`.
- O override fixa `SANDBOX_PROVIDER=docker` e `SANDBOX_FALLBACK_LOCAL=false`,
  cria o volume `sandbox` em `/sandbox` e define `SANDBOX_WORKDIR_ROOT=/sandbox`
  e `SANDBOX_VOLUMES_FROM=demand-pipeline-worker`.
- `SANDBOX_PROVIDER`, `SANDBOX_IMAGE`, `SANDBOX_TIMEOUT`, `SANDBOX_FALLBACK_LOCAL`,
  `SANDBOX_WORKDIR_ROOT` e `SANDBOX_VOLUMES_FROM` são configuráveis por env.

## Segurança
- Montar `/var/run/docker.sock` dá poder equivalente a root no host; use apenas em
  ambiente confiável e com o override. O provider padrão é `local`.
- Fail-closed: uma falha/timeout de infraestrutura não executa o alvo no worker.
- O container do alvo tem limites de recursos e capabilities reduzidas, mas continua
  com rede bridge (pip) e executa código do alvo; não é um sandbox de kernel.
- Risco residual: egress de rede irrestrito no container de instalação/teste; para
  ambientes hostis, usar imagem pré-construída + rede restrita/proxy.

## Limitações
- Um container por AC (custo de startup e de `pip install` por execução).
- Depende de rede para instalar `pytest`/dependências do alvo.
- O `SANDBOX_IMAGE` precisa ter Python/pip; pacotes de sistema do alvo não são instalados.
