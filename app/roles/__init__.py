"""Platform roles (Oracle, Morpheus, Smith, Neo, Merovingian)."""

from app.roles.morpheus import MorpheusError, plan_from_expectation
from app.roles.neo import NeoError, apply_artifacts
from app.roles.oracle import OracleError, expectation_from_state
from app.roles.orchestrator import DeliveryResult, OrchestratorError, run_delivery
from app.roles.smith import smith_review
from app.roles.smith_llm import llm_review, review_artifacts

__all__ = [
    "DeliveryResult",
    "MorpheusError",
    "NeoError",
    "OracleError",
    "OrchestratorError",
    "apply_artifacts",
    "expectation_from_state",
    "llm_review",
    "plan_from_expectation",
    "review_artifacts",
    "run_delivery",
    "smith_review",
]
