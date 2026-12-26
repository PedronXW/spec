"""F-034: assembleia engine."""

from app.contracts import Finding, RoleVerdict
from app.roles.assembly import assemble


def vote(role, verdict="approved", findings=None):
    return RoleVerdict(role=role, verdict=verdict, findings=findings or [])


def test_quorum_majority_approves():
    out = assemble(
        [
            vote("oracle"),
            vote("morpheus"),
            vote("smith"),
            vote("architect"),
            vote("merovingian"),
        ]
    )
    assert out.status == "approved_for_dev_review"
    assert out.quorum_met is True
    assert out.majority is True
    assert out.correction_list is None


def test_grave_blocks_and_correction_list():
    grave = Finding(severity="critical", file="app/x.py", issue="bug", suggestion="fix")
    out = assemble(
        [
            vote("oracle"),
            vote("morpheus"),
            vote("smith", "changes_required", [grave]),
            vote("architect"),
            vote("merovingian"),
        ]
    )
    assert out.status == "changes_required"
    assert out.correction_list is not None
    item = out.correction_list.items[0]
    assert item.owner_role == "smith"
    assert item.target == "app/x.py"
    assert item.severity == "critical"
    assert item.acceptance_check


def test_no_quorum_or_tie_needs_human():
    out = assemble([vote("oracle")])
    assert out.status == "needs_human_decision"
    assert out.quorum_met is False

    tie = assemble(
        [
            vote("oracle"),
            vote("morpheus"),
            vote("smith", "changes_required"),
            vote("architect", "changes_required"),
        ]
    )
    assert tie.status == "needs_human_decision"
    assert tie.majority is False


def test_correction_list_derivation():
    findings = [
        Finding(severity="high", file="a.py", issue="x", suggestion="do x"),
        Finding(severity="medium", file="b.py", issue="y"),
    ]
    out = assemble(
        [
            vote("oracle"),
            vote("morpheus"),
            vote("smith", "changes_required", findings),
        ]
    )
    assert len(out.correction_list.items) == 2
    assert {i.target for i in out.correction_list.items} == {"a.py", "b.py"}
    assert out.unresolved == findings
