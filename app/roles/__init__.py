"""Platform roles (Oracle, Morpheus, Smith, Neo, Merovingian, Assembleia)."""

from app.roles.assembly import assemble
from app.roles.assembly_loop import LoopResult, run_assembly_loop
from app.roles.human_gate import (
    HumanDecisionResult,
    HumanGateError,
    apply_human_decision,
)
from app.roles.morpheus import MorpheusError, plan_from_expectation
from app.roles.neo import NeoError, apply_artifacts
from app.roles.oracle import OracleError, expectation_from_state
from app.roles.orchestrator import DeliveryResult, OrchestratorError, run_delivery
from app.roles.smith import smith_review
from app.roles.smith_llm import llm_review, review_artifacts

__all__ = [
    "DeliveryResult",
    "HumanDecisionResult",
    "HumanGateError",
    "LoopResult",
    "MorpheusError",
    "NeoError",
    "OracleError",
    "OrchestratorError",
    "apply_artifacts",
    "apply_human_decision",
    "assemble",
    "expectation_from_state",
    "llm_review",
    "plan_from_expectation",
    "review_artifacts",
    "run_assembly_loop",
    "run_delivery",
    "smith_review",
]
