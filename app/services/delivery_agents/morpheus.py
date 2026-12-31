"""Morpheus: converte ExpectationPack em PlanDAG."""

from app.domain.contracts import ExpectationPack, PlanDAG, PlanNode

TOOL_BY_KIND = {
    "structural": "inspect",
    "behavioral": "implement",
    "e2e": "verify",
}


class MorpheusError(Exception):
    pass


def plan_from_expectation(
    expectation: ExpectationPack, test_plan: list[dict] | None = None
) -> PlanDAG:
    criteria = expectation.acceptance_criteria
    if not criteria:
        raise MorpheusError("expectativa sem critérios de aceite")

    ac_ids = {str(ac.get("id")) for ac in criteria}
    if len(ac_ids) != len(criteria):
        raise MorpheusError("critérios de aceite duplicados")

    cases: dict[str, dict] = {}
    for case in test_plan or []:
        ac_id = str(case.get("ac_id", ""))
        if ac_id in ac_ids and ac_id not in cases:
            cases[ac_id] = case

    nodes: list[PlanNode] = []
    for ac in criteria:
        ac_id = str(ac.get("id"))
        case = cases.get(ac_id, {})
        tool = TOOL_BY_KIND.get(str(case.get("test_kind", "behavioral")), "implement")
        depends_on = [
            f"T-{dep}"
            for dep in (ac.get("depends_on") or [])
            if str(dep) in ac_ids
        ]
        nodes.append(
            PlanNode(
                id=f"T-{ac_id}",
                title=str(ac.get("title") or ac.get("description") or ac_id),
                tool=tool,
                depends_on=depends_on,
                acceptance_checks=[ac_id],
                params=case.get("params") or {},
            )
        )
    return PlanDAG(nodes=nodes)
