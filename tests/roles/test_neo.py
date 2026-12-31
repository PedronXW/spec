"""F-030: Neo executor de artefatos."""

import pytest

from app.services.delivery_agents.neo import NeoError, apply_artifacts


def _artifact(path, content="x\n"):
    return {"path": path, "content": content}


def test_apply_artifacts(tmp_path):
    applied = apply_artifacts(
        tmp_path,
        [_artifact("app/a.py", "A = 1\n"), _artifact("docs/readme.md", "# hi\n")],
    )
    assert applied == ["app/a.py", "docs/readme.md"]
    assert (tmp_path / "app" / "a.py").read_text() == "A = 1\n"
    assert (tmp_path / "docs" / "readme.md").read_text() == "# hi\n"


@pytest.mark.parametrize("path", ["/etc/passwd", "../escape.py", "a/../../b.py"])
def test_rejects_traversal(tmp_path, path):
    with pytest.raises(NeoError):
        apply_artifacts(tmp_path, [_artifact(path)])
    assert not (tmp_path.parent / "escape.py").exists()


def test_duplicate_conflict(tmp_path):
    with pytest.raises(NeoError):
        apply_artifacts(
            tmp_path,
            [_artifact("app/a.py", "A = 1\n"), _artifact("app/a.py", "A = 2\n")],
        )
    applied = apply_artifacts(
        tmp_path,
        [_artifact("app/a.py", "A = 1\n"), _artifact("app/a.py", "A = 1\n")],
    )
    assert applied == ["app/a.py"]
