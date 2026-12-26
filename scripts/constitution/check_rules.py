"""Validate the product constitution structure (silent on success)."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from checks import CHECKS  # noqa: E402

EXPECTED = [
    "C-TENANT-001",
    "C-TENANT-002",
    "C-LOG-001",
    "C-SEC-001",
    "C-DATA-001",
    "C-AUTH-001",
    "C-OPS-001",
    "C-GATE-001",
    "C-EVID-001",
    "C-LANG-001",
    "C-SANDBOX-001",
    "C-PROV-001",
]
FORBIDDEN = ["C-PRIV", "aluno", "student", "matrícula", "matricula", "nota do aluno"]
ALLOWED_SCANS = {
    f"python3 scripts/constitution/checks.py {name}" for name in CHECKS
}


def sections(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].split("—")[0].strip()
            result[current] = ""
        elif current is not None:
            result[current] += line + "\n"
    return result


def scan_of(body: str) -> str | None:
    lines = [
        line.strip()[len("- scan:") :].strip().strip("`")
        for line in body.splitlines()
        if line.strip().startswith("- scan:")
    ]
    if len(lines) != 1:
        return None
    return lines[0]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="docs/constitution.md")
    args = parser.parse_args(argv)
    path = Path(args.file)
    errors: list[str] = []
    if not path.is_file():
        print(f"{path}: constituição ausente")
        return 1

    text = path.read_text(encoding="utf-8")
    ids = [
        line[3:].split("—")[0].strip()
        for line in text.splitlines()
        if line.startswith("## ") and line[3:].startswith("C-")
    ]
    if len(ids) != len(set(ids)):
        errors.append(f"{path}: regra duplicada")
    found = sections(text)
    used: set[str] = set()
    for rule in EXPECTED:
        if rule not in found:
            errors.append(f"{path}: regra ausente: {rule}")
            continue
        command = scan_of(found[rule])
        if command is None:
            errors.append(f"{path}: regra sem exatamente um scan: {rule}")
            continue
        if command not in ALLOWED_SCANS:
            errors.append(f"{path}: scan não permitido em {rule}: {command}")
            continue
        if command in used:
            errors.append(f"{path}: scan duplicado em {rule}: {command}")
        used.add(command)
    for rule in sorted(set(found) - set(EXPECTED)):
        if rule.startswith("C-"):
            errors.append(f"{path}: regra inesperada: {rule}")
    if len(used) != len(EXPECTED):
        errors.append(f"{path}: scans únicos insuficientes ({len(used)}/{len(EXPECTED)})")
    lowered = text.lower()
    for term in FORBIDDEN:
        if term.lower() in lowered:
            errors.append(f"{path}: termo de educação residual: {term}")

    for error in errors:
        print(error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
