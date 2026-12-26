"""F-050: contrato da extensão VS Code."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "vscode-extension" / "package.json"
SRC = ROOT / "vscode-extension" / "src" / "extension.ts"


def test_package_commands():
    data = json.loads(PKG.read_text(encoding="utf-8"))
    assert data["engines"]["vscode"]
    commands = {item["command"] for item in data["contributes"]["commands"]}
    assert {"demandPipeline.whoami", "demandPipeline.evidence"} <= commands


def test_extension_uses_cli():
    text = SRC.read_text(encoding="utf-8")
    assert "demandPipeline.whoami" in text
    assert "demandPipeline.evidence" in text
    assert "execFile" in text
    assert "DP_TOKEN" in text
    assert "demandPipeline" in text
    assert "token" in text


def test_evidence_prompts():
    text = SRC.read_text(encoding="utf-8")
    assert "showInputBox" in text
    assert "Project ID" in text
    assert "Run ID" in text
