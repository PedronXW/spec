"""F-038: ferramentas de documentação."""

import pytest

from app.architect.tools.docs import DocsError, generate_docs, validate_docs


def test_generate_docs():
    out = generate_docs("RAG", {"Usage": "run it", "License": "MIT"})
    assert out.startswith("# RAG\n")
    assert "## Usage" in out and "run it" in out
    assert out.index("## Usage") < out.index("## License")
    assert generate_docs("RAG", {"Usage": "run it"}) == generate_docs(
        "RAG", {"Usage": "run it"}
    )


def test_validate_docs():
    content = "# Doc\n\n## Usage\nx\n\n## License\ny\n"
    assert validate_docs(content, ["usage", "License"]) == []
    assert validate_docs(content, ["Usage", "Contributing"]) == ["Contributing"]


def test_errors_and_empty():
    with pytest.raises(DocsError):
        generate_docs("", {"Usage": "x"})
    assert validate_docs("", ["A", "B"]) == ["A", "B"]
