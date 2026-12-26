"""Gerador de testes estruturais determinísticos."""

import re


class ToolError(Exception):
    pass


def _slug(ac_id: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "_", ac_id.lower()).strip("_")
    return value or "ac"


def generate_file_test(path: str, ac_id: str = "AC-001") -> dict:
    if not path.strip():
        raise ToolError("caminho vazio")
    slug = _slug(ac_id)
    content = (
        "from pathlib import Path\n\n"
        f"def test_{slug}_file():\n"
        f"    content = Path({path!r}).read_text(encoding=\"utf-8\")\n"
        "    assert content.strip()\n"
    )
    return {
        "path": f"tests/test_{slug}_file.py",
        "content": content,
        "ac_id": ac_id,
    }


def generate_sections_test(
    path: str, sections: list[str], ac_id: str = "AC-001"
) -> dict:
    if not path.strip():
        raise ToolError("caminho vazio")
    if not sections:
        raise ToolError("seções vazias")
    slug = _slug(ac_id)
    lines = [
        "from pathlib import Path",
        "",
        f"def test_{slug}_sections():",
        f"    content = Path({path!r}).read_text(encoding=\"utf-8\").lower()",
        "    assert content.strip()",
    ]
    for section in sections:
        lines.append(f"    assert \"## {section.strip().lower()}\" in content")
    content = "\n".join(lines) + "\n"
    return {
        "path": f"tests/test_{slug}_sections.py",
        "content": content,
        "ac_id": ac_id,
    }
