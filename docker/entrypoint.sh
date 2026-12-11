#!/bin/sh
set -e

echo "[demand-pipeline] criando schema (idempotente)..."
python -c "from app.db.session import Base, engine; import app.db.models; Base.metadata.create_all(engine)"
echo "[demand-pipeline] schema ok"

exec "$@"
