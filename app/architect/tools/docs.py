"""Ferramentas de documentação: gerar e validar seções."""


class DocsError(Exception):
    pass


def generate_docs(title: str, sections: dict[str, str]) -> str:
    if not title.strip():
        raise DocsError("título vazio")
    lines = [f"# {title.strip()}"]
    for name, body in sections.items():
        lines.extend(["", f"## {name.strip()}", "", body.strip()])
    return "\n".join(lines).rstrip() + "\n"


def validate_docs(content: str, required_sections: list[str]) -> list[str]:
    lowered = content.lower()
    return [
        section
        for section in required_sections
        if f"## {section.strip().lower()}" not in lowered
    ]
