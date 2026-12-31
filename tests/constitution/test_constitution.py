"""F-016: constituição do produto e checks executáveis."""

import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONSTITUTION = ROOT / "docs" / "constitution.md"
SCRIPTS = ROOT / "scripts" / "constitution"

EXPECTED_RULES = [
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
CHECK_NAMES = [
    "secrets",
    "logs",
    "provider_keys",
    "gate",
    "language",
    "tenant",
    "sandbox",
    "data",
    "ops",
    "route_auth",
    "auth",
    "evidence",
]


def _sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].split("—")[0].strip()
            sections[current] = ""
        elif current is not None:
            sections[current] += line + "\n"
    return sections


def _scan_commands(text: str) -> list[str]:
    return [
        line.strip()[len("- scan:") :].strip().strip("`")
        for line in text.splitlines()
        if line.strip().startswith("- scan:")
    ]


def _run_check(name: str, root: Path):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "checks.py"), name, "--root", str(root)],
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_constitution_has_all_rules():
    assert CONSTITUTION.is_file(), "docs/constitution.md ausente"
    text = CONSTITUTION.read_text(encoding="utf-8")
    sections = _sections(text)
    assert set(sections) == set(EXPECTED_RULES)
    assert len(sections) == len(EXPECTED_RULES)
    lowered = text.lower()
    for forbidden in FORBIDDEN:
        assert forbidden.lower() not in lowered, f"preset de educação residual: {forbidden}"
    for rule, body in sections.items():
        assert "scan:" in body, f"{rule} sem scan executável"


def test_scans_silent_on_repo():
    text = CONSTITUTION.read_text(encoding="utf-8")
    commands = _scan_commands(text)
    assert len(commands) == len(EXPECTED_RULES)
    for command in commands:
        parts = shlex.split(command)
        assert parts[:2] == ["python3", "scripts/constitution/checks.py"]
        parts[0] = sys.executable
        proc = subprocess.run(
            parts,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert proc.returncode == 0, f"scan falhou: {command}\n{proc.stdout}\n{proc.stderr}"
        assert proc.stdout.strip() == "", f"scan não silencioso: {command}\n{proc.stdout}"
        assert proc.stderr.strip() == "", f"scan com stderr: {command}\n{proc.stderr}"


def _compliant_fixture(root: Path) -> None:
    (root / "app" / "pipeline").mkdir(parents=True, exist_ok=True)
    (root / "app" / "pipeline" / "conventions.py").write_text(
        'DEFAULT_ARTIFACT_LANGUAGE = "en"\n'
        'POLICY = "Write ALL generated artifacts in English. '
        'Never translate text supplied by the user; preserve it verbatim."\n',
        encoding="utf-8",
    )
    (root / "app" / "api" / "routes").mkdir(parents=True, exist_ok=True)
    (root / "app" / "api" / "routes" / "projects.py").write_text(
        "from app.api.deps import CurrentUserDep\n", encoding="utf-8"
    )
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "constitution.md").write_text(
        "## C-EVID-001 — evidence\n- scan: true\n", encoding="utf-8"
    )
    (root / "tests" / "constitution").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "constitution" / "test_evidence_required.py").write_text(
        "def test_placeholder():\n    assert True\n", encoding="utf-8"
    )
    (root / "docker-compose.yaml").write_text(
        "services:\n  x:\n    image: busybox\n", encoding="utf-8"
    )
    (root / "app" / "services").mkdir(parents=True, exist_ok=True)
    (root / "app" / "services" / "event_store.py").write_text(
        "def build_evidence_pack():\n    return {}\n", encoding="utf-8"
    )
    (root / "app" / "x.py").write_text("# safe\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("name", "relative", "content"),
    [
        ("secrets", "app/x.py", 'API_TOKEN = "supersecretvalue123"\n'),
        ("logs", "app/x.py", 'logger.info("user email leaked")\n'),
        (
            "provider_keys",
            "app/x.py",
            'OPENAI_API_KEY = "sk-abcdefghijklmnopqrstuvwx"\n',
        ),
        ("gate", "app/x.py", 'merge_policy = "auto"\n'),
        (
            "language",
            "app/pipeline/conventions.py",
            'DEFAULT_ARTIFACT_LANGUAGE = "pt"\n',
        ),
        ("tenant", "app/x.py", "skip_tenant = True\n"),
        (
            "sandbox",
            "docker-compose.yaml",
            "services:\n  x:\n    network_mode: host\n",
        ),
        ("data", "app/x.py", "session.delete(user)\n"),
        ("ops", "app/x.py", "from app.private.module import x\n"),
        (
            "route_auth",
            "app/api/routes/x.py",
            'from fastapi import APIRouter\nrouter = APIRouter()\n\n'
            '@router.post("/x")\ndef x():\n    return {}\n',
        ),
        (
            "auth",
            "app/api/routes/x.py",
            'from fastapi import APIRouter\nrouter = APIRouter()\n\n'
            '@router.post("/x")\ndef x():\n    return {}\n',
        ),
        ("evidence", "README.md", "x\n"),
    ],
)
def test_checks_detect_violations(tmp_path, name, relative, content):
    target = tmp_path / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

    proc = _run_check(name, tmp_path)

    assert proc.returncode != 0, f"{name} não detectou violação"
    assert proc.stdout.strip(), f"{name} não reportou a violação"


def test_checks_pass_on_compliant_fixture(tmp_path):
    _compliant_fixture(tmp_path)
    for name in CHECK_NAMES:
        proc = _run_check(name, tmp_path)
        assert proc.returncode == 0, f"{name} falhou em fixture conforme:\n{proc.stdout}"
        assert proc.stdout.strip() == "", f"{name} não silencioso:\n{proc.stdout}"


def test_validator_rejects_incomplete(tmp_path):
    bad = tmp_path / "constitution.md"
    bad.write_text("## C-TENANT-001 — isolamento\n- scan: true\n", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_rules.py"), "--file", str(bad)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode != 0
    assert proc.stdout.strip()

    good = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_rules.py"), "--file", str(CONSTITUTION)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert good.returncode == 0
    assert good.stdout.strip() == ""


def _validator_rc(path: Path):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "check_rules.py"), "--file", str(path)],
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_validator_rejects_duplicate_scans(tmp_path):
    text = CONSTITUTION.read_text(encoding="utf-8")
    text = text.replace(
        "python3 scripts/constitution/checks.py logs",
        "python3 scripts/constitution/checks.py secrets",
    )
    target = tmp_path / "constitution.md"
    target.write_text(text, encoding="utf-8")
    proc = _validator_rc(target)
    assert proc.returncode != 0
    assert "duplicado" in proc.stdout


def test_validator_rejects_duplicate_rules(tmp_path):
    text = CONSTITUTION.read_text(encoding="utf-8")
    text += (
        "\n## C-TENANT-001 — duplicada\n"
        "- scan: python3 scripts/constitution/checks.py tenant\n"
    )
    target = tmp_path / "constitution.md"
    target.write_text(text, encoding="utf-8")
    proc = _validator_rc(target)
    assert proc.returncode != 0
    assert "duplicada" in proc.stdout or "duplicado" in proc.stdout


def test_validator_rejects_forbidden_term(tmp_path):
    text = CONSTITUTION.read_text(encoding="utf-8") + "\ntermo aluno\n"
    target = tmp_path / "constitution.md"
    target.write_text(text, encoding="utf-8")
    proc = _validator_rc(target)
    assert proc.returncode != 0
    assert "educação" in proc.stdout
