"""Planos e entitlements (código; Stripe virá depois)."""

from app.billing.errors import BillingError

_PLANS = {
    "free": {
        "projects": 1,
        "members": 3,
        "autonomous": False,
        "assist": True,
        "assembly": False,
        "architect_tools": False,
        "audit_export": False,
        "included_credits": 100,
    },
    "starter": {
        "projects": 5,
        "members": 10,
        "autonomous": True,
        "assist": True,
        "assembly": True,
        "architect_tools": True,
        "audit_export": False,
        "included_credits": 1000,
    },
    "pro": {
        "projects": 50,
        "members": 50,
        "autonomous": True,
        "assist": True,
        "assembly": True,
        "architect_tools": True,
        "audit_export": True,
        "included_credits": 5000,
    },
}


def plans() -> list[str]:
    return list(_PLANS)


def plan_entitlements(name: str) -> dict:
    if name not in _PLANS:
        raise BillingError(f"plano desconhecido: {name}")
    return dict(_PLANS[name])
