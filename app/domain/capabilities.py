"""Capability flags per project."""

DEFAULT_CAPABILITIES = {
    "autonomous": True,
    "assist": True,
    "assembly": True,
    "architect_tools": True,
    "audit_export": False,
}


class InvalidCapabilitiesError(ValueError):
    pass


def normalize_capabilities(value: dict | None) -> dict | None:
    if value is None:
        return None
    unknown = set(value) - set(DEFAULT_CAPABILITIES)
    if unknown:
        raise InvalidCapabilitiesError(
            f"capabilities desconhecidas: {sorted(unknown)}"
        )
    for key, flag in value.items():
        if not isinstance(flag, bool):
            raise InvalidCapabilitiesError(f"capability {key} deve ser booleana")
    return dict(value)


def capability_enabled(config, name: str) -> bool:
    if hasattr(config, "capabilities"):
        raw = config.capabilities or {}
    elif isinstance(config, dict):
        raw = config.get("capabilities") or {}
    else:
        raw = {}
    return bool(raw.get(name, DEFAULT_CAPABILITIES.get(name, False)))


def merged_capabilities(raw: dict | None) -> dict:
    return {**DEFAULT_CAPABILITIES, **(raw or {})}
