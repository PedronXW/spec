"""Assembleia: agrega votos, quórum, maioria e CorrectionList."""

from app.contracts import (
    AssemblyVerdict,
    CorrectionItem,
    CorrectionList,
    Finding,
    RoleVerdict,
)

BLOCKING = {"critical", "high"}
QUORUM = 3


def _correction_list(findings: list[tuple[str, Finding]]) -> CorrectionList:
    items = []
    for index, (role, finding) in enumerate(findings, start=1):
        items.append(
            CorrectionItem(
                id=f"C-{index}",
                owner_role=role,
                target=finding.file,
                change=finding.suggestion or finding.issue,
                severity=finding.severity,
                acceptance_check=f"resolver: {finding.issue}"[:500],
            )
        )
    return CorrectionList(cycle=1, items=items)


def assemble(votes: list[RoleVerdict]) -> AssemblyVerdict:
    valid = len(votes)
    quorum = valid >= QUORUM
    approvals = sum(1 for vote in votes if vote.verdict == "approved")
    majority = quorum and approvals > valid / 2

    findings = [(vote.role, finding) for vote in votes for finding in vote.findings]
    blocking = [finding for _, finding in findings if finding.severity in BLOCKING]
    unresolved = [finding for _, finding in findings]

    if blocking:
        status = "changes_required"
    elif quorum and majority:
        status = "approved_for_dev_review"
    else:
        status = "needs_human_decision"

    correction_list = _correction_list(findings) if blocking else None
    return AssemblyVerdict(
        status=status,
        votes=votes,
        correction_list=correction_list,
        unresolved=unresolved,
        quorum_met=quorum,
        majority=majority,
    )
