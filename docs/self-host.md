# Self-host

Pré-requisitos:
- Docker + Docker Compose
- `JWT_SECRET` forte (>=32 bytes, não `change-me`)
- `DATABASE_URL` Postgres
- `CORS_ORIGINS` explícito em https (sem localhost)
- Credenciais reais para o gate final F-058 (GitHub App, Stripe, Supabase, provider LLM)

Execução:
```bash
cp .env.example .env
docker compose up -d --build
curl -f http://localhost:8000/health
PYTHON=.venv/bin/python python scripts/selfhost_check.py
```

O `scripts/real_gate.py` lista credenciais ainda ausentes e deve sair 0 antes de
declarar o "v1 pronto".
