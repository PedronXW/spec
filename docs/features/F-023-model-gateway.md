# F-023 — Model gateway multi-provider

## O que foi feito

Gateway único com roteamento por etapa, fallback, validação de schema e registro
de uso, com adapters Ollama/OpenRouter/OpenAI/Bedrock.

Arquivos:
- `app/llm/gateway.py` — `ModelGateway`, providers, `Usage`, fallback.
- `app/config/settings.py` — fallback, modelos por etapa, chaves/região.
- `tests/llm/test_gateway.py`.

## Critérios de aceite

- **AC-001** — Seleção de provedor e modelo por etapa. Provado por `test_provider_selection_and_stage_model`.
- **AC-002** — Fallback na ordem configurada, com provedor/modelo/uso no resultado. Provado por `test_fallback`.
- **AC-003** — Tentativas e uso (tokens/latência/etapa) registrados. Provado por `test_usage`.
- **AC-004** — Provider desconhecido, JSON/schema inválido e falha total geram erro claro. Provado por `test_errors` e `test_all_providers_fail`.

## Validação

```bash
python -m pytest tests/llm/test_gateway.py -q
python -m pytest -q
ruff check app tests/llm
```

## Limitações / próximos passos

Integração nos nós do pipeline (Oráculo/Morpheus/Smith/Neo) entra na F-025+.
Bedrock exige boto3 e credenciais (F-058); testes usam provedores fake.
