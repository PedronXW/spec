"""Convenções globais do produto (política de linguagem e docs canônicos)."""

DEFAULT_ARTIFACT_LANGUAGE = "en"

# Seções canônicas em inglês por tipo de documento.
DOC_SECTIONS: dict[str, list[str]] = {
    "readme": [
        "introduction",
        "installation",
        "usage",
        "contributing",
        "license",
    ],
    "adr": ["context", "decision", "consequences"],
    "contributing": [
        "contributing guidelines",
        "how to contribute",
        "code of conduct",
        "reporting issues",
        "pull requests",
        "license",
    ],
    "changelog": ["changelog"],
}

_README = ("readme.md", "docs/readme.md")


def canonical_sections(path: str) -> list[str]:
    """Seções canônicas (EN) aplicáveis ao caminho de documentação."""
    posix = path.replace("\\", "/").lower()
    name = posix.rsplit("/", 1)[-1]
    if "adr" in posix and name.endswith(".md"):
        return DOC_SECTIONS["adr"]
    if name.startswith("readme"):
        return DOC_SECTIONS["readme"]
    if name.startswith("contributing"):
        return DOC_SECTIONS["contributing"]
    if name.startswith("changelog"):
        return DOC_SECTIONS["changelog"]
    return []


def language_policy(language: str | None = None) -> str:
    """Instrução de idioma aplicada a todo prompt de geração."""
    lang = (language or DEFAULT_ARTIFACT_LANGUAGE).lower()
    if lang.startswith("en"):
        return (
            "Write ALL generated artifacts in English: code, identifiers, "
            "docstrings, comments, test names and documentation sections. "
            "Never translate text supplied by the user (demand title/description, "
            "quoted or backticked content); preserve it verbatim."
        )
    return (
        f"Write ALL generated artifacts in '{lang}'. "
        "Never translate text supplied by the user; preserve it verbatim."
    )


def resolve_language(knowledge: dict | None) -> str:
    value = (knowledge or {}).get("artifact_language")
    return str(value or DEFAULT_ARTIFACT_LANGUAGE)
