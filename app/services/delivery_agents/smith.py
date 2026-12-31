"""Smith: revisão determinística de artefatos (sem LLM)."""

import ast
import re

from app.domain.contracts import Finding, ReviewVerdict

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(
        r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token)\b"
        r"\s*[:=]\s*[\"'][^\"']{8,}[\"']"
    ),
]
DESTRUCTIVE_PATTERNS = [
    re.compile(r"rm\s+-rf\s+/(?:\s|$)"),
    re.compile(r"shutil\.rmtree\(\s*[\"']/"),
    re.compile(r"os\.system\(\s*[\"']rm -rf /"),
]


def smith_review(
    artifacts: list[dict], *, allowed_paths: list[str] | None = None
) -> ReviewVerdict:
    findings: list[Finding] = []
    allowed = set(allowed_paths or [])

    for artifact in artifacts:
        path = str(artifact.get("path", ""))
        content = str(artifact.get("content", ""))

        if allowed and path not in allowed:
            findings.append(
                Finding(
                    severity="high",
                    file=path or "<desconhecido>",
                    issue="arquivo fora dos alvos permitidos",
                    suggestion="alinhar com target_files do projeto",
                )
            )

        if path.endswith(".py"):
            try:
                ast.parse(content)
            except SyntaxError as exc:
                findings.append(
                    Finding(
                        severity="critical",
                        file=path or "<desconhecido>",
                        line=exc.lineno,
                        issue=f"código não compila: {exc.msg}",
                        suggestion="corrigir a sintaxe",
                    )
                )

        if any(pattern.search(content) for pattern in SECRET_PATTERNS):
            findings.append(
                Finding(
                    severity="critical",
                    file=path or "<desconhecido>",
                    issue="possível segredo literal no código",
                    suggestion="mover para variável de ambiente/secret manager",
                )
            )

        if any(pattern.search(content) for pattern in DESTRUCTIVE_PATTERNS):
            findings.append(
                Finding(
                    severity="high",
                    file=path or "<desconhecido>",
                    issue="padrão destrutivo proibido",
                    suggestion="remover operação destrutiva",
                )
            )

    return ReviewVerdict(
        status="changes_required" if findings else "approved",
        findings=findings,
        blocking_severities=["critical", "high"],
    )
