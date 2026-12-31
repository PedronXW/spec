#!/usr/bin/env python3
"""Gate estático de dependências entre camadas (F-055).

Regras:
- rotas não importam DB/repositórios/SDK externo;
- services não importam sessão/ORM direto nem FastAPI;
- nodes do pipeline não importam DB/repositórios nem adapters externos;
- apenas `app/repositories` e `app/db` importam `app.db.models`.

Violações atuais ficam congeladas em `.architecture-baseline.txt`; uma violação
nova (ou uma entrada obsoleta) falha o gate. Use `--update` para regravar o
baseline após remover dívida.
"""

from __future__ import annotations

import argparse
import ast
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXTERNAL_ROOTS = {
    "aiohttp",
    "asyncio",
    "boto3",
    "celery",
    "docker",
    "github",
    "http",
    "httpx",
    "langfuse",
    "multiprocessing",
    "os",
    "pty",
    "redis",
    "requests",
    "socket",
    "stripe",
    "subprocess",
    "urllib",
    "urllib3",
}

# Adapters internos que ainda são acessados por camadas de cima; a dívida fica
# no baseline e deve ser zerada pelas specs de repositories/services.
INTERNAL_ADAPTER_ROOTS = (
    "app.repositories.external",
    "app.services.gateway",
    "app.repositories.external.preview_local",
    "app.repositories.external.repo_scanner",
    "app.repositories.external",
)

ORM_ROOT = "app.db.models"
ORM_ROOTS = (ORM_ROOT,)
FASTAPI_ROOTS = ("fastapi",)
PERSISTENCE_ROOTS = ("app.db", "app.repositories", "sqlalchemy")
DB_ROOTS = ("app.db",)


@dataclass(frozen=True)
class Violation:
    rule: str
    path: str
    module: str

    def key(self) -> str:
        return f"{self.rule}\t{self.path}\t{self.module}"


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _resolve_from(module: str | None, level: int, path: Path, root: Path) -> str:
    if not level:
        return module or ""
    rel = path.relative_to(root).with_suffix("")
    parts = list(rel.parts)
    base = parts[: max(0, len(parts) - level)]
    if module:
        base.extend(module.split("."))
    return ".".join(base)


def _imports(path: Path, root: Path) -> list[tuple[int, str]]:
    with tokenize.open(path) as handle:
        tree = ast.parse(handle.read())
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom):
            module = _resolve_from(node.module, node.level, path, root)
            if module:
                found.append((node.lineno, module))
    return found


def _matches(module: str, prefixes: tuple[str, ...]) -> bool:
    return any(module == prefix or module.startswith(prefix + ".") for prefix in prefixes)


def _external(module: str) -> bool:
    root = module.split(".", 1)[0]
    return root in EXTERNAL_ROOTS


def _sqlalchemy_imports(path: Path, root: Path) -> list[str]:
    """Imports de SQLAlchemy em services; permite apenas o type hint Session."""
    with tokenize.open(path) as handle:
        tree = ast.parse(handle.read())
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "sqlalchemy" or alias.name.startswith("sqlalchemy."):
                    out.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = _resolve_from(node.module, node.level, path, root)
            if not module.startswith("sqlalchemy"):
                continue
            names = {alias.name for alias in node.names}
            if module == "sqlalchemy.orm" and names <= {"Session"}:
                continue
            out.append(module)
    return out


def _violations_for(path: Path, root: Path) -> list[Violation]:
    rel = _relative(path, root)
    out: list[Violation] = []
    try:
        imports = _imports(path, root)
    except (SyntaxError, UnicodeDecodeError, OSError, ValueError):
        return [Violation("parse_error", rel, "<unparseable>")]
    for _line, module in imports:
        if rel.startswith("app/api/routes/"):
            if _matches(module, PERSISTENCE_ROOTS):
                out.append(Violation("route_no_persistence", rel, module))
            if _external(module) or _matches(module, INTERNAL_ADAPTER_ROOTS):
                out.append(Violation("route_no_external", rel, module))
        if rel.startswith("app/services/"):
            if _matches(module, DB_ROOTS):
                out.append(Violation("service_no_persistence", rel, module))
            if _matches(module, FASTAPI_ROOTS):
                out.append(Violation("service_no_fastapi", rel, module))
            if _external(module):
                out.append(Violation("service_no_external", rel, module))
        if rel.startswith("app/pipeline/nodes/"):
            if _matches(module, DB_ROOTS):
                out.append(Violation("node_no_persistence", rel, module))
            if _external(module) or _matches(module, INTERNAL_ADAPTER_ROOTS):
                out.append(Violation("node_no_external", rel, module))
        if _matches(module, ORM_ROOTS):
            if not (rel.startswith("app/db/") or rel.startswith("app/repositories/")):
                out.append(Violation("orm_only_in_repositories", rel, module))
    if rel.startswith("app/services/"):
        for module in _sqlalchemy_imports(path, root):
            out.append(Violation("service_no_sqlalchemy", rel, module))
    return out


def collect_violations(root: Path) -> list[Violation]:
    violations: set[Violation] = set()
    app = root / "app"
    if not app.is_dir():
        return []
    for path in app.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        violations.update(_violations_for(path, root))
    return sorted(violations, key=lambda v: v.key())


def read_baseline(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    return {line for line in lines if line and not line.startswith("#")}


def write_baseline(path: Path, violations: list[Violation]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# rule\tpath\tmodule", *(v.key() for v in violations)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Architecture dependency gate")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--baseline", type=Path, default=None)
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if not (root / "app").is_dir():
        print(f"erro: {root}/app não existe", file=sys.stderr)
        return 2
    if args.baseline is None:
        baseline_path = root / ".architecture-baseline.txt"
    elif args.baseline.is_absolute():
        baseline_path = args.baseline
    else:
        baseline_path = root / args.baseline
    violations = collect_violations(root)
    keys = {v.key() for v in violations}

    if args.update:
        previous = read_baseline(baseline_path)
        write_baseline(baseline_path, violations)
        added = sorted(keys - previous)
        removed = sorted(previous - keys)
        for key in added:
            print(f"ADDED\t{key}")
        for key in removed:
            print(f"REMOVED\t{key}")
        print(f"baseline atualizado: {len(keys)} violação(ões)")
        return 0

    baseline = read_baseline(baseline_path)
    new = sorted(keys - baseline)
    stale = sorted(baseline - keys)

    for key in new:
        print(f"NEW\t{key}")
    for key in stale:
        print(f"STALE\t{key}")

    if new or stale:
        print(
            "arquitetura: corrija as violações novas ou rode "
            "`python scripts/architecture_check.py --update` após remover dívida."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
