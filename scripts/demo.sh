#!/usr/bin/env bash
# specs — demonstração guiada do produto (Modo 1 + Modo 2 com board mock).
# Uso: bash scripts/demo.sh
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${DEMO_DIR:-$(mktemp -d /tmp/specs-demo-XXXX)}"

# prioriza o binário nativo se existir; senão usa o CLI via node
if [ -n "${SPECS_BIN:-}" ] && [ -x "$SPECS_BIN" ]; then
  SPECS="$SPECS_BIN"
elif [ -x "$ROOT/build/bin/specs" ]; then
  SPECS="$ROOT/build/bin/specs"
else
  SPECS="node $ROOT/cli/dist/cli.js"
fi

step() { printf '\n\033[1;34m▶ %s\033[0m\n' "$1"; }
ok() { printf '\033[1;32m  ✓ %s\033[0m\n' "$1"; }
cmd() { printf '\n\033[0;90m$ %s\033[0m\n' "$*"; }

echo "== specs demo =="
echo "workdir: $WORK"
echo "comando: $SPECS"
echo "demo terminará em $WORK (apague com: rm -rf \"$WORK\")"

# ---------------------------------------------------------------- Modo 1
step "MODELO 1 — dev individual (100% local)"
cd "$WORK"
cmd "$SPECS init"
$SPECS init >/dev/null 2>&1 && ok "projeto .spec criado"

cmd "$SPECS new \"Inscrição de alunos\""
$SPECS new "Inscrição de alunos" >/dev/null 2>&1 && ok "feature F-001 criada"

FD="$(ls -d .spec/features/F-001-* 2>/dev/null | head -1)"
cmd "specs gate F-001 spec  (criteria vazio → deve falhar)"
$SPECS gate F-001 spec 2>&1 | tail -2
echo "  exit: $?"

cmd "preenchendo spec.md, criteria.reg, assumptions.reg..."
cat > "$FD/spec.md" <<'EOF'
# F-001 — Inscrição de alunos

## Histórias
- U-001 — Como secretária, quero cadastrar inscrição com CPF, para registrar entrada.

## Critérios
- AC-001 — [U-001]
- AC-002 — [U-001]
EOF
printf 'AC-001\tU-001\tCPF válido aceito\tT-SPEC\nAC-002\tU-001\tCPF inválido recusado\tT-SPEC\n' > "$FD/criteria.reg"
printf 'A-001\tA\tconfirmed\tAmbiente autenticado\n' > "$FD/assumptions.reg"

cmd "$SPECS gate F-001 spec"
$SPECS gate F-001 spec 2>&1 | tail -1

cmd "TDD: escreve teste ANTES e registra prova por AC"
mkdir -p src
cat > src/test.js <<'EOF'
const pass = [true, true].every(Boolean);
if (!pass) process.exit(1);
console.log('ok 2/2');
EOF
$SPECS prove F-001 AC-001 "node src/test.js" T-SPEC >/dev/null 2>&1 && ok "AC-001 provado"
$SPECS prove F-001 AC-002 "node src/test.js" T-SPEC >/dev/null 2>&1 && ok "AC-002 provado"

cmd "$SPECS gate F-001 tests"
$SPECS gate F-001 tests 2>&1 | tail -1

cmd "$SPECS proof F-001  (veredito mecânico)"
$SPECS proof F-001 2>&1

cmd "$SPECS reconcile F-001 && specs constitution scan"
$SPECS reconcile F-001 2>&1 | tail -1
$SPECS constitution scan 2>&1 | tail -1

# ------------------------------------------------------------- workspace UI
step "SPEC WORKSPACE (web UI local — prova visível)"
cmd "$SPECS serve --port 7373  (abra http://localhost:7373)"
( $SPECS serve --port 7373 >/dev/null 2>&1 & )
sleep 1
curl -s localhost:7373/features >/dev/null 2>&1 && ok "UI respondendo em http://localhost:7373"
curl -s "localhost:7373/features" | python3 -m json.tool 2>/dev/null | head -12 || true
pkill -f "serve --port 7373" 2>/dev/null || true

# ---------------------------------------------------------------- Modo 2
step "MODELO 2 — time via board (control-plane + orquestrador, board mock)"
cmd "SPECS_BOARD=mock pnpm --filter @specs/backend start  (loop automático)"
( cd "$ROOT" && SPECS_BOARD=mock SPECS_PORT=7374 node backend/dist/main.js > "$WORK/backend.log" 2>&1 & )
sleep 2
curl -s localhost:7374/health >/dev/null 2>&1 && ok "backend Modo 2 respondendo em :7374"
echo "tasks ingeridas/processadas:"
curl -s localhost:7374/tasks 2>/dev/null | python3 -m json.tool 2>/dev/null || true
pkill -f "backend/dist/main.js" 2>/dev/null || true

echo
echo "== fim da demo =="
echo "logs: $WORK/backend.log"
echo "limpe com: rm -rf \"$WORK\""