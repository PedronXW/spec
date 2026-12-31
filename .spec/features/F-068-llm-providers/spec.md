# F-068 — Providers OpenRouter e Bedrock

## Contexto

A stack LLM atual só usa Ollama. OpenRouter/OpenAI/Bedrock foram removidos junto
com o gateway antigo; agora voltam no desenho Repository → Provider.

## Histórias de usuário

- <U-001> **Como** operador, **quero** escolher o provider LLM, **para** usar
  Ollama em dev e OpenRouter/Bedrock em produção.
- <U-002> **Como** mantenedor, **quero** fallback e structured output uniformes,
  **para** não duplicar lógica por provider.

## Critérios de aceite

- AC-001 — [U-001] Registry aceita `ollama`, `openrouter`, `openai` e `bedrock`.
- AC-002 — [U-001] `LLM_FALLBACK_PROVIDERS` define a cadeia de fallback.
- AC-003 — [U-002] Structured output funciona via json_mode (Ollama),
  json_schema (OpenRouter/OpenAI) e toolConfig (Bedrock).
- AC-004 — [U-002] Chave ausente, HTTP ≥400, resposta inválida e validação
  Pydantic falham com erro claro e permitem fallback.
- AC-005 — [U-001] `LLM_MODEL_<STAGE>` seleciona modelo por etapa.
- AC-006 — [U-002] Suíte existente e novos testes de provider/fallback verdes.
- AC-007 — [U-001] README, `.env.example` e doc da feature atualizados.

## Suposições

- A-001 — `boto3` é extra opcional `bedrock`. — confirmada
- A-002 — OpenAI é suportado como provider compatível, além de OpenRouter. — confirmada
- A-003 — Langfuse nativo para HTTP/Bedrock fica para spec futura; aqui há span OTel. — confirmada
