"""Neo: aplica artefatos em uma árvore de trabalho segura."""

from pathlib import Path, PurePosixPath


class NeoError(Exception):
    pass


def _safe_relative(raw: str) -> PurePosixPath:
    if not raw or not raw.strip():
        raise NeoError("caminho vazio")
    path = PurePosixPath(raw)
    if path.is_absolute() or ".." in path.parts:
        raise NeoError(f"caminho inseguro: {raw}")
    if ":" in path.parts[0]:
        raise NeoError(f"caminho inseguro: {raw}")
    return path


def apply_artifacts(root: Path, artifacts: list[dict]) -> list[str]:
    root = Path(root).resolve()
    seen: dict[str, str] = {}
    applied: set[str] = set()

    for artifact in artifacts:
        raw = str(artifact.get("path", ""))
        content = str(artifact.get("content", ""))
        relative = _safe_relative(raw)
        key = relative.as_posix()
        if key in seen and seen[key] != content:
            raise NeoError(f"conteúdo divergente para {key}")
        seen[key] = content

        target = (root / relative).resolve()
        if target != root and root not in target.parents:
            raise NeoError(f"caminho fora da raiz: {raw}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        applied.add(key)

    return sorted(applied)
