#!/bin/sh
set -e

echo "[demand-pipeline] criando schema (idempotente)..."
python -c "from app.db.session import Base, engine, ensure_postgres_columns; import app.db.models; import app.pipeline.checkpointer; Base.metadata.create_all(engine); ensure_postgres_columns(engine)"
echo "[demand-pipeline] schema ok"

if [ -n "${GITHUB_TOKEN:-}" ]; then
  git config --global url."https://x-access-token:${GITHUB_TOKEN}@github.com/".insteadOf "https://github.com/"
fi

exec "$@"
