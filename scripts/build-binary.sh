#!/usr/bin/env bash
# Compila o binário nativo do specs para a plataforma atual (Bun compile).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/build/bin/specs}"

# garante que o engine esteja construído (o CLI importa de @specs/engine dist)
pnpm --filter @specs/engine build

mkdir -p "$(dirname "$OUT")"
bun build "$ROOT/cli/src/cli.ts" --compile --outfile "$OUT"
echo "binário: $OUT"
echo "uso: $OUT version"