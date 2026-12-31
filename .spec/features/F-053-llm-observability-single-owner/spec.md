# F-053 — Observabilidade Langfuse com dono único

## Contexto

Hoje a telemetria cria um client `Langfuse(...)` a partir de `Settings`, enquanto o
`LLMService` cria `CallbackHandler()` sem argumentos. O handler chama
`langfuse.get_client()` internamente e pode inicializar um segundo client a partir
de variáveis de ambiente, ignorando `Settings` e a ordem de inicialização.

## Histórias de usuário

- <U-001> **Como** mantenedor da plataforma, **quero** um único dono do client
  Langfuse, **para** que traces da aplicação e do LLM usem a mesma configuração.
- <U-002> **Como** desenvolvedor, **quero** que o callback do LLM use o client já
  inicializado pela telemetria, **para** não perder traces nem criar client por
  engano quando o eval ou um script roda fora da app.

## Critérios de aceite

- AC-001 — [U-001] A telemetria expõe `ensure_langfuse_client(settings)`,
  idempotente, que cria/retorna o client a partir de `Settings` e retorna `None`
  quando a telemetria está desligada ou faltam chaves.
- AC-002 — [U-002] O `LLMService` inicializa/consulta o client da telemetria com
  o seu próprio `Settings` antes de criar o `CallbackHandler`, passa a
  `public_key` e não anexa callback quando o client não existe.
- AC-003 — [U-001] Se o callback for criado antes de `setup_telemetry`, nenhum
  client baseado só em env é registrado; o resource manager único usa o
  `host`, `environment` e `should_export_span` de `Settings`.
- AC-004 — [U-001] O encerramento continua com dono único: `shutdown_telemetry`
  encerra o client uma vez, limpa a referência e ignora chamadas seguintes.
- AC-005 — [U-002] `docs/features/F-053-llm-observability-single-owner.md`
  documenta cada AC implementado.

## Suposições (status: aberto|confirmada|rejeitada)

- A-001 — O Langfuse SDK continua sendo o backend OTLP; não trocamos de backend
  nesta feature. — confirmada
- A-002 — Nenhum contrato público da API muda. — confirmada
- A-003 — A unificação do `LLMService` com o `ModelGateway` fica para uma spec
  seguinte; aqui só unificamos o dono do client Langfuse. — confirmada
