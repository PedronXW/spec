"""Decisão humana sobre o veredito da assembleia."""

from dataclasses import dataclass

from app.contracts import AssemblyVerdict

VALID_DECISIONS = {"approve", "reject", "extra_cycles"}


class HumanGateError(Exception):
    pass


@dataclass
class HumanDecisionResult:
    verdict: AssemblyVerdict
    extra_cycles: bool = False


def apply_human_decision(
    verdict: AssemblyVerdict, decision: str
) -> HumanDecisionResult:
    if decision not in VALID_DECISIONS:
        raise HumanGateError(f"decisão inválida: {decision}")
    if decision == "approve":
        return HumanDecisionResult(
            verdict=verdict.model_copy(
                update={"status": "approved_for_dev_review"}
            )
        )
    if decision == "reject":
        return HumanDecisionResult(
            verdict=verdict.model_copy(update={"status": "changes_required"})
        )
    return HumanDecisionResult(
        verdict=verdict.model_copy(update={"status": "changes_required"}),
        extra_cycles=True,
    )
