"""implement: normaliza chaves TOML com caracteres especiais."""

from app.pipeline.nodes import implement as module
from app.pipeline.state import Implementation


def test_quote_toml_bracket_keys():
    raw = "[project]\npsycopg[binary] = '*'\n"
    out = module._quote_toml_keys(raw)
    assert '"psycopg[binary]" = \'*\'' in out


def test_parse_implementation_quotes_toml():
    impl = Implementation(
        files=[{"path": "pyproject.toml", "content": "psycopg[binary] = '*'\n"}]
    )
    files = module._parse_implementation(impl, "", ["pyproject.toml"])
    assert '"psycopg[binary]"' in files[0]["content"]
