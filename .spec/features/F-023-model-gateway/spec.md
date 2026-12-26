# F-023 — Model gateway multi-provider

## Histórias de usuário
- <U-001> **Como** plataforma, **quero** um gateway único para provedores de LLM, **para** rotear por etapa e trocar provedor sem tocar no código de negócio.
- <U-002> **Como** operador, **quero** fallback entre provedores e registro de uso, **para** manter disponibilidade e controlar custo.
- <U-003> **Como** segurança, **quero** chaves fora do código e erros claros, **para** falhar de forma segura.

## Critérios de aceite
- AC-001 — [U-001] O gateway seleciona o provedor configurado e aplica override de modelo por etapa.
- AC-002 — [U-002] Falha do provedor primário aciona fallback na ordem configurada; resultado expõe provedor/modelo/uso.
- AC-003 — [U-002] Cada chamada registra tentativas e uso (etapa, provedor, modelo, tokens, latência).
- AC-004 — [U-003] Provedor desconhecido/sem configuração e JSON/schema inválidos geram erro claro; adapters seguem o protocolo.

## Suposições
- A-001 — Adapters: ollama (dev), openrouter/openai (OpenAI-compatible), bedrock (boto3 lazy). — confirmada
- A-002 — Chaves via env; nenhuma chave no código; testes usam provedores fake. — confirmada
- A-003 — Saída JSON é validada no schema; tokens vêm da resposta (0 se ausente). — confirmada
- A-004 — Integração no pipeline fica para F-025+. — confirmada
- A-005 — Fallback via `LLM_FALLBACK_PROVIDERS` (lista separada por vírgula). — confirmada
- A-006 — Modelos por etapa via `LLM_MODEL_<STAGE>`; default `LLM_MODEL`. — confirmada

## Perguntas em aberto
- Nenhuma.
