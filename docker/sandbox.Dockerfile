FROM python:3.12-slim

# Stack-base do alvo: permite demandas de fundação (antes do pyproject existir)
# importarem a stack declarada pelo projeto. Demandas posteriores instalam as
# dependências declaradas no pyproject do próprio alvo.
RUN pip install --no-cache-dir \
    "pydantic>=2" \
    "pydantic-settings>=2" \
    "fastapi>=0.115" \
    "uvicorn[standard]>=0.30" \
    "sqlalchemy>=2" \
    "psycopg[binary]>=3.1" \
    "pgvector>=0.2" \
    "redis>=5" \
    "httpx>=0.27" \
    "PyYAML>=6" \
    pytest \
    pytest-cov

WORKDIR /work
