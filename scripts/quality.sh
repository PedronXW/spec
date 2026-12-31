#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-python3}"

$PYTHON -m ruff check app tests scripts
$PYTHON -m pytest -q

$PYTHON scripts/architecture_check.py
$PYTHON scripts/constitution/check_rules.py
$PYTHON scripts/constitution/checks.py secrets
$PYTHON scripts/constitution/checks.py logs
$PYTHON scripts/constitution/checks.py provider_keys
$PYTHON scripts/constitution/checks.py gate
$PYTHON scripts/constitution/checks.py tenant
$PYTHON scripts/constitution/checks.py sandbox
$PYTHON scripts/constitution/checks.py data
$PYTHON scripts/constitution/checks.py ops
$PYTHON scripts/constitution/checks.py route_auth
$PYTHON scripts/constitution/checks.py auth
$PYTHON scripts/constitution/checks.py language
$PYTHON scripts/constitution/checks.py evidence
