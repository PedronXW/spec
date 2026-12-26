"""Laço de correção da assembleia (até 2 correções)."""

from collections.abc import Callable
from dataclasses import dataclass

from app.contracts import AssemblyVerdict, CorrectionList, RoleVerdict
from app.roles.assembly import assemble


@dataclass
class LoopResult:
    verdict: AssemblyVerdict
    cycles: int
    history: list[AssemblyVerdict]


def run_assembly_loop(
    initial_votes: list[RoleVerdict],
    correct_fn: Callable[[CorrectionList], list[RoleVerdict]],
    max_cycles: int = 2,
) -> LoopResult:
    verdict = assemble(initial_votes)
    history = [verdict]
    cycles = 0

    while verdict.status != "approved_for_dev_review" and cycles < max_cycles:
        corrections = verdict.correction_list or CorrectionList(
            cycle=cycles + 1, items=[]
        )
        verdict = assemble(correct_fn(corrections))
        history.append(verdict)
        cycles += 1

    if verdict.status != "approved_for_dev_review":
        verdict = verdict.model_copy(update={"status": "needs_human_decision"})
        history[-1] = verdict

    return LoopResult(verdict=verdict, cycles=cycles, history=history)
