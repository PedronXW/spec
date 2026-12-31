# F-068 — Providers OpenRouter e Bedrock

## O que foi feito

### AC-001 — Registry de providers
`repositories/external/llm_providers.py` implementa `OllamaProvider`,
`OpenAICompatibleProvider` (OpenRouter/OpenAI) e `BedrockProvider`.

### AC-002 — Fallback
`LLMRepository` monta a cadeia `[LLM_PROVIDER, *LLM_FALLBACK_PROVIDERS]` e tenta
na ordem, registrando tentativa/erro por provider.

### AC-003 — Structured output
- Ollama: `json_mode` com fallback function-calling.
- OpenRouter/OpenAI: `response_format=json_schema`.
- Bedrock: `converse` com `toolConfig`.

### AC-004 — Erros
Chave ausente, HTTP ≥400, rede, JSON inválido e validação Pydantic viram
`ProviderError`/`LLMUnavailableError`, permitindo fallback.

### AC-005 — Modelo por stage
`LLM_MODEL_CLASSIFY`, `ANALYZE`, `TEST`, `REVIEW` e `IMPLEMENT` sobrepõem o
modelo default; os nodes passam o stage correspondente.

### AC-006 — Testes
Novos testes cobrem OpenRouter (HTTP mock), Bedrock (client fake), fallback,
provider desconhecido e modelo por stage.

### AC-007 — Docs/config
README, `.env.example` e este documento atualizados. `httpx` passou para
dependência principal e `boto3` ficou como extra opcional `bedrock`.

## Validação

```bash
python -m pytest tests/test_llm_providers.py tests/test_llm_robustness.py -q
python -m pytest -q
```
