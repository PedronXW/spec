# F-053 — Observabilidade Langfuse com dono único

## Contexto
A telemetria criava um client `Langfuse` com `Settings`, enquanto o
`LLMService` criava `CallbackHandler()` sem argumentos. O handler chamava
`langfuse.get_client()` internamente e podia inicializar outro client a partir
de variáveis de ambiente, ignorando `Settings` e a ordem de inicialização.

## O que foi feito

### AC-001 — Client único via telemetria
- `app/integrations/telemetry.py`: novo `ensure_langfuse_client(settings)`,
  idempotente, que cria/retorna o client a partir de `Settings` e retorna `None`
  quando a telemetria está desligada ou faltam chaves.
- `_configure_provider` reutiliza o mesmo client (`_create_langfuse_client`), sem
  duplicar a criação.

### AC-002 — LLM usa o client da telemetria
- `app/integrations/llm.py`: `_callbacks()` chama
  `ensure_langfuse_client(self.settings)` antes de criar o `CallbackHandler` e
  passa `public_key`. Sem client, nenhum callback é anexado.

### AC-003 — Ordem de inicialização não muda a configuração
- Criar o callback antes de `setup_telemetry` não registra client por env: o
  client único usa `host`, `environment` e `should_export_span` de `Settings`.
- Se o client já existe com outra configuração (`public_key`/`host`/`env`), o
  helper mantém o client existente e retorna `None` para não rotear traces para
  o lugar errado.

### AC-004 — Shutdown com dono único
- `shutdown_telemetry` é idempotente: encerra o client uma vez, limpa a
  referência e ignora chamadas seguintes no mesmo processo.
- Os testes usam fakes do SDK e resetam o estado global da telemetria entre
  casos, sem criar client/threads reais.

### AC-005 — Documentação
- Este documento cita cada AC implementado.

## Validação

```bash
/home/pedro/dev/spec/.venv/bin/python -m pytest tests/test_llm_observability.py tests/test_telemetry.py -q
```

## Notas
- A unificação do `LLMService` com o `ModelGateway` fica para uma spec seguinte;
  aqui o foco é o dono único do client Langfuse.
