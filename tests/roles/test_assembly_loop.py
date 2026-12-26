"""F-035: laço de correção da assembleia."""

from app.contracts import CorrectionList, Finding, RoleVerdict
from app.roles.assembly_loop import run_assembly_loop


def vote(role, verdict="approved", findings=None):
    return RoleVerdict(role=role, verdict=verdict, findings=findings or [])


def approved_votes():
    return [vote("oracle"), vote("morpheus"), vote("smith")]


def blocked_votes():
    grave = Finding(severity="critical", file="app/x.py", issue="bug")
    return [
        vote("oracle"),
        vote("morpheus"),
        vote("smith", "changes_required", [grave]),
    ]


def test_immediate_approval():
    result = run_assembly_loop(approved_votes(), lambda corrections: approved_votes())
    assert result.cycles == 0
    assert len(result.history) == 1
    assert result.verdict.status == "approved_for_dev_review"


def test_one_correction_then_approval():
    calls = []

    def correct(corrections: CorrectionList):
        calls.append(corrections)
        return approved_votes()

    result = run_assembly_loop(blocked_votes(), correct)
    assert result.cycles == 1
    assert len(result.history) == 2
    assert result.verdict.status == "approved_for_dev_review"
    assert calls[0].items


def test_two_corrections_then_human():
    calls = []

    def correct(corrections: CorrectionList):
        calls.append(corrections)
        return blocked_votes()

    result = run_assembly_loop(blocked_votes(), correct)
    assert result.cycles == 2
    assert len(result.history) == 3
    assert len(calls) == 2
    assert result.verdict.status == "needs_human_decision"
    assert result.verdict.unresolved
