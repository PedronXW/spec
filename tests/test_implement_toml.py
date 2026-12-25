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


def test_sanitize_pyproject_drops_missing_license_file():
    raw = '[project]\nlicense = { file = "LICENSE" }\n'
    out = module._sanitize_pyproject(raw, {"pyproject.toml"})
    assert 'text = "Proprietary"' in out


def test_sanitize_pyproject_keeps_existing_license_file():
    raw = '[project]\nlicense = { file = "LICENSE" }\n'
    out = module._sanitize_pyproject(raw, {"LICENSE"})
    assert 'file = "LICENSE"' in out


def test_sanitize_pyproject_adds_hatch_packages():
    raw = (
        "[build-system]\nrequires = ['hatchling']\n"
        "build-backend = 'hatchling.build'\n"
    )
    out = module._sanitize_pyproject(raw, {"pyproject.toml"})
    assert '[tool.hatch.build.targets.wheel]' in out
    assert 'packages = ["app"]' in out


def test_reconcile_compose_extension():
    files = [{"path": "docker-compose.yml", "content": "services: {}\n"}]
    out = module._reconcile_paths(files, {"docker-compose.yaml"})
    assert out[0]["path"] == "docker-compose.yaml"


def test_reconcile_keeps_unknown_paths_out():
    files = [{"path": "other.txt", "content": "x"}]
    out = module._reconcile_paths(files, {"Dockerfile"})
    assert out == []


def test_sanitize_pyproject_adds_readme_and_license():
    raw = '[project]\nname = "x"\n'
    out = module._sanitize_pyproject(raw, {"pyproject.toml"})
    assert 'readme = "README.md"' in out
    assert 'license = { text = "Proprietary" }' in out
