"""Platform roles (Oracle, Morpheus, Smith, Neo, Merovingian)."""

from app.roles.morpheus import MorpheusError, plan_from_expectation
from app.roles.oracle import OracleError, expectation_from_state

__all__ = [
    "MorpheusError",
    "OracleError",
    "expectation_from_state",
    "plan_from_expectation",
]
