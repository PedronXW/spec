"""Executable scans for the product constitution (silent on success)."""

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".spec",
    ".venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "trees",
    "dist",
    "build",
    ".ruff_cache",
    ".mypy_cache",
    ".tox",
    ".cache",
    ".next",
    "htmlcov",
    ".coverage",
}
BINARY_SUFFIXES = {
    ".ico", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".woff", ".woff2",
    ".ttf", ".eot", ".pdf", ".zip", ".gz", ".pyc", ".so", ".dll", ".exe", ".bin",
}
PLACEHOLDERS = {
    "",
    "change-me",
    "changeme",
    "postgres",
    "minio123",
    "dummy",
    "test",
    "example",
    "your-secret",
    "secret",
}
PUBLIC_ROUTES = {"/register", "/login", "/refresh"}
ROUTE_METHODS = {"get", "post", "put", "patch", "delete"}


def iter_files(root: Path, subdirs=None):
    root = Path(root).resolve()
    bases = [root / sub for sub in subdirs] if subdirs else [root]
    for base in bases:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            try:
                rel = path.resolve().relative_to(root)
            except ValueError:
                continue
            parts = set(rel.parts)
            if parts & SKIP_DIRS:
                continue
            if "scripts" in parts and "constitution" in parts:
                continue
            if "tests" in parts:
                continue
            if path.suffix.lower() in BINARY_SUFFIXES:
                continue
            yield path


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _unreadable(path: Path) -> str:
    return f"{path}: arquivo ilegível"


def grep(root: Path, subdirs, patterns) -> list[str]:
    out: list[str] = []
    compiled = [re.compile(p) for p in patterns]
    for path in iter_files(root, subdirs):
        text = read_text(path)
        if text is None:
            out.append(_unreadable(path))
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if any(pattern.search(line) for pattern in compiled):
                out.append(f"{path}:{number}: {line.strip()[:200]}")
    return out


def _is_tracked(root: Path, path: Path) -> bool:
    try:
        rel = path.resolve().relative_to(Path(root).resolve())
    except ValueError:
        return False
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--error-unmatch", str(rel)],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def check_secrets(root: Path) -> list[str]:
    patterns = [
        r"sk-[A-Za-z0-9]{20,}",
        r"AKIA[0-9A-Z]{16}",
        r"ghp_[A-Za-z0-9]{30,}",
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    ]
    compiled = [re.compile(p) for p in patterns]
    assignment = re.compile(
        r"(?i)\b(password|passwd|secret|api[_-]?key|api[_-]?token|access[_-]?token|auth[_-]?token)\b"
        r"\s*[:=]\s*[\"']([^\"']{8,})[\"']"
    )
    out: list[str] = []
    for path in iter_files(root, ["app", "scripts"]):
        text = read_text(path)
        if text is None:
            out.append(_unreadable(path))
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if any(pattern.search(line) for pattern in compiled):
                out.append(f"{path}:{number}: possível segredo literal")
                continue
            match = assignment.search(line)
            if match and match.group(2).lower() not in PLACEHOLDERS:
                out.append(f"{path}:{number}: possível segredo literal")
    return out


def check_logs(root: Path) -> list[str]:
    sensitive = re.compile(
        r"(?i)(password|senha|token|secret|api[_-]?key|cpf|cnpj|email|telefone|matricula)"
    )
    log = re.compile(r"logger\.|print\(")
    out: list[str] = []
    for path in iter_files(root, ["app"]):
        text = read_text(path)
        if text is None:
            out.append(_unreadable(path))
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if log.search(line) and sensitive.search(line):
                out.append(f"{path}:{number}: log com dado sensível")
    return out


def check_provider_keys(root: Path) -> list[str]:
    patterns = [
        r"sk-[A-Za-z0-9]{20,}",
        r"AKIA[0-9A-Z]{16}",
        r"ghp_[A-Za-z0-9]{30,}",
        r"OPENROUTER_API_KEY\s*=\s*[\"'][^\"']{8,}[\"']",
        r"OPENAI_API_KEY\s*=\s*[\"'][^\"']{8,}[\"']",
        r"ANTHROPIC_API_KEY\s*=\s*[\"'][^\"']{8,}[\"']",
        r"AWS_SECRET_ACCESS_KEY\s*=\s*[\"'][^\"']{8,}[\"']",
    ]
    compiled = [re.compile(p) for p in patterns]
    out: list[str] = []
    for path in iter_files(root, None):
        if path.name == ".env" and not _is_tracked(root, path):
            continue
        text = read_text(path)
        if text is None:
            out.append(_unreadable(path))
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if any(pattern.search(line) for pattern in compiled):
                out.append(f"{path}:{number}: possível chave de provider")
    return out


def check_gate(root: Path) -> list[str]:
    return grep(
        root,
        ["app"],
        [
            r"merge_policy\s*=\s*[\"']auto[\"']",
            r"auto_merge\s*=\s*True",
            r"--auto-merge",
        ],
    )


def check_tenant(root: Path) -> list[str]:
    return grep(
        root,
        ["app"],
        [r"\b(skip_tenant|all_tenants|tenant_ignore|unscoped)\b"],
    )


def check_sandbox(root: Path) -> list[str]:
    patterns = [r"network_mode:\s*[\"']?host[\"']?", r"--network[= ]host"]
    out: list[str] = []
    for path in iter_files(root, None):
        rel_parts = path.resolve().relative_to(Path(root).resolve()).parts
        if "docs" in rel_parts or "scripts/constitution" in "/".join(rel_parts):
            continue
        text = read_text(path)
        if text is None:
            out.append(_unreadable(path))
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if any(re.search(pattern, line) for pattern in patterns):
                out.append(f"{path}:{number}: host network proibido")
    return out


def check_data(root: Path) -> list[str]:
    pattern = re.compile(
        r"(?i)(?:\.delete\(\s*(user|company|account)|"
        r"delete\(\s*(User|Company|Account)|"
        r"DELETE FROM (users|companies|accounts))"
    )
    out: list[str] = []
    for path in iter_files(root, ["app"]):
        text = read_text(path)
        if text is None:
            out.append(_unreadable(path))
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if pattern.search(line):
                out.append(f"{path}:{number}: exclusão sem anonimização explícita")
    return out


def check_ops(root: Path) -> list[str]:
    return grep(
        root,
        ["app"],
        [
            r"(?:from|import|require)\s+[^\n]*(/private/|/secret/|/internal/)",
            r"(?:from|import)\s+[^\n]*\.(private|secret|internal)\.",
        ],
    )


AUTH_ANNOTATIONS = {"CurrentUserDep", "ApiTokenPrincipalDep"}


def _annotation_has_current(annotation) -> bool:
    if annotation is None:
        return False
    return any(
        (isinstance(node, ast.Name) and node.id in AUTH_ANNOTATIONS)
        or (isinstance(node, ast.Attribute) and node.attr in AUTH_ANNOTATIONS)
        for node in ast.walk(annotation)
    )


def _route_violations(root: Path, methods: set[str]) -> list[str]:
    routes = Path(root) / "app" / "api" / "routes"
    if not routes.exists():
        return []
    out: list[str] = []
    for path in routes.glob("*.py"):
        if path.name in {"__init__.py", "errors.py"}:
            continue
        text = read_text(path)
        if text is None:
            out.append(_unreadable(path))
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError:
            out.append(f"{path}: não compila")
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                target = decorator.func if isinstance(decorator, ast.Call) else decorator
                if not (isinstance(target, ast.Attribute) and target.attr in methods):
                    continue
                route_path = None
                if (
                    isinstance(decorator, ast.Call)
                    and decorator.args
                    and isinstance(decorator.args[0], ast.Constant)
                ):
                    route_path = decorator.args[0].value
                if path.name == "auth.py" and route_path in PUBLIC_ROUTES:
                    continue
                args = [
                    *node.args.posonlyargs,
                    *node.args.args,
                    *node.args.kwonlyargs,
                ]
                if not any(_annotation_has_current(arg.annotation) for arg in args):
                    out.append(f"{path}:{node.lineno}: {node.name} sem CurrentUserDep")
    return out


def check_route_auth(root: Path) -> list[str]:
    return _route_violations(root, ROUTE_METHODS)


def check_auth(root: Path) -> list[str]:
    return _route_violations(root, {"post", "put", "patch", "delete"})


def check_language(root: Path) -> list[str]:
    conventions = Path(root) / "app" / "pipeline" / "conventions.py"
    if not conventions.exists():
        return [f"{conventions}: política de idioma ausente"]
    text = read_text(conventions)
    if text is None:
        return [_unreadable(conventions)]
    required = [
        'DEFAULT_ARTIFACT_LANGUAGE = "en"',
        "English",
        "Never translate text supplied by the user",
    ]
    return [f"{conventions}: ausente: {item}" for item in required if item not in text]


def check_evidence(root: Path) -> list[str]:
    root = Path(root)
    constitution = root / "docs" / "constitution.md"
    placeholder = root / "tests" / "constitution" / "test_evidence_required.py"
    out: list[str] = []
    text = read_text(constitution) if constitution.exists() else None
    if text is None or "C-EVID-001" not in text:
        out.append(f"{constitution}: regra C-EVID-001 ausente")
    if not placeholder.exists():
        out.append(f"{placeholder}: teste/evidência obrigatória ausente")
    service = root / "app" / "services" / "event_store.py"
    service_text = read_text(service) if service.exists() else None
    if service_text is None or "build_evidence_pack" not in service_text:
        out.append(f"{service}: event store/evidence pack ausente")
    return out


CHECKS = {
    "secrets": check_secrets,
    "logs": check_logs,
    "provider_keys": check_provider_keys,
    "gate": check_gate,
    "tenant": check_tenant,
    "sandbox": check_sandbox,
    "data": check_data,
    "ops": check_ops,
    "route_auth": check_route_auth,
    "auth": check_auth,
    "language": check_language,
    "evidence": check_evidence,
}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("check", choices=sorted(CHECKS))
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)
    violations = CHECKS[args.check](Path(args.root))
    for violation in violations:
        print(violation)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
