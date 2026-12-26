"""F-036: decisão humana."""

import pytest

from app.contracts import AssemblyVerdict
from app.roles.human_gate import HumanGateError, apply_human_decision


def _verdict() -> AssemblyVerdict:
    return AssemblyVerdict(
        status="needs_human_decision", quorum_met=False, majority=False
    )


def test_approve():
    out = apply_human_decision(_verdict(), "approve")
    assert out.verdict.status == "approved_for_dev_review"
    assert out.extra_cycles is False


def test_reject():
    out = apply_human_decision(_verdict(), "reject")
    assert out.verdict.status == "changes_required"


def test_extra_cycles():
    out = apply_human_decision(_verdict(), "extra_cycles")
    assert out.verdict.status == "changes_required"
    assert out.extra_cycles is True


def test_invalid():
    with pytest.raises(HumanGateError):
        apply_human_decision(_verdict(), "merge")
