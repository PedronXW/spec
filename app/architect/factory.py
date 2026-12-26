"""Fábrica de ferramentas a partir de templates."""

from app.contracts import ToolManifest

_TEMPLATES = {
    "docs": {
        "description": "docs generator/validator",
        "entrypoint": "python -m app.architect.tools.docs",
        "inputs": {"path": "str", "sections": "object"},
        "outputs": {"content": "str"},
        "policy": {"network": False},
        "sandbox": {},
    },
    "tests": {
        "description": "structural test generator",
        "entrypoint": "python -m app.architect.tools.tests",
        "inputs": {"path": "str", "sections": "array"},
        "outputs": {"path": "str", "content": "str"},
        "policy": {"network": False},
        "sandbox": {},
    },
}


class FactoryError(Exception):
    pass


def build_manifest(kind: str, name: str, version: str = "1.0.0") -> ToolManifest:
    template = _TEMPLATES.get(kind)
    if template is None:
        raise FactoryError(f"template desconhecido: {kind}")
    return ToolManifest(
        name=name,
        version=version,
        entrypoint=template["entrypoint"],
        description=template["description"],
        inputs=template["inputs"],
        outputs=template["outputs"],
        policy=template["policy"],
        sandbox=template["sandbox"],
    )
