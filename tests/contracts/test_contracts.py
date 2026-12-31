"""F-017: contratos compartilhados v1 (estritos, versionados, serializáveis)."""

import re

import pytest
from pydantic import ValidationError

from app.domain import contracts
from app.domain.contracts import (
    AssemblyVerdict,
    CorrectionItem,
    CorrectionList,
    Event,
    EvidencePack,
    ExpectationPack,
    Finding,
    PlanDAG,
    PlanNode,
    ReviewVerdict,
    RoleVerdict,
    ToolManifest,
)

MODELS = {
    "Event": Event,
    "Finding": Finding,
    "ReviewVerdict": ReviewVerdict,
    "EvidencePack": EvidencePack,
    "ExpectationPack": ExpectationPack,
    "PlanDAG": PlanDAG,
    "ToolManifest": ToolManifest,
    "CorrectionList": CorrectionList,
    "AssemblyVerdict": AssemblyVerdict,
}
SAMPLES = {
    "Event": {
        "type": "run.started",
        "actor": "oracle",
        "tenant_id": "t",
        "project_id": "p",
    },
    "Finding": {"severity": "high", "file": "app/x.py", "issue": "boom"},
    "ReviewVerdict": {"status": "approved"},
    "EvidencePack": {"run_id": "r", "project_id": "p"},
    "ExpectationPack": {"demand_id": "d", "summary": "sum"},
    "PlanDAG": {},
    "ToolManifest": {"name": "docs", "version": "1.0.0", "entrypoint": "cmd"},
    "CorrectionList": {"cycle": 1},
    "AssemblyVerdict": {
        "status": "needs_human_decision",
        "quorum_met": False,
        "majority": False,
    },
}
SUPPORTING = {
    "PlanNode": PlanNode,
    "CorrectionItem": CorrectionItem,
    "RoleVerdict": RoleVerdict,
}
SUPPORTING_SAMPLES = {
    "PlanNode": {"id": "T-1", "title": "t", "tool": "docs"},
    "CorrectionItem": {
        "id": "C-1",
        "owner_role": "smith",
        "target": "app/x.py",
        "change": "fix",
        "severity": "high",
        "acceptance_check": "pytest",
    },
    "RoleVerdict": {"role": "oracle", "verdict": "approved"},
}
SUPPORTING_REQUIRED = {
    "PlanNode": ["id", "title", "tool"],
    "CorrectionItem": [
        "id",
        "owner_role",
        "target",
        "change",
        "severity",
        "acceptance_check",
    ],
    "RoleVerdict": ["role", "verdict"],
}
REQUIRED = {
    "Event": ["type", "actor", "tenant_id", "project_id"],
    "Finding": ["severity", "file", "issue"],
    "ReviewVerdict": ["status"],
    "EvidencePack": ["run_id", "project_id"],
    "ExpectationPack": ["demand_id", "summary"],
    "PlanDAG": [],
    "ToolManifest": ["name", "version", "entrypoint"],
    "CorrectionList": ["cycle"],
    "AssemblyVerdict": ["status", "quorum_met", "majority"],
}


def test_exports():
    exported = {
        "Event",
        "Finding",
        "ReviewVerdict",
        "EvidencePack",
        "ExpectationPack",
        "PlanDAG",
        "ToolManifest",
        "CorrectionList",
        "AssemblyVerdict",
    }
    assert exported <= set(dir(contracts))
    assert exported <= set(contracts.__all__)
    assert re.fullmatch(r"\d+\.\d+\.\d+", contracts.CONTRACT_VERSION)


def test_strict_validation():
    for name, model in MODELS.items():
        instance = model.model_validate(SAMPLES[name])
        assert instance is not None
        for field in REQUIRED[name]:
            payload = dict(SAMPLES[name])
            payload.pop(field)
            with pytest.raises(ValidationError):
                model.model_validate(payload)
        with pytest.raises(ValidationError):
            model.model_validate({**SAMPLES[name], "unexpected": 1})
    for name, model in SUPPORTING.items():
        assert model.model_validate(SUPPORTING_SAMPLES[name]) is not None
        for field in SUPPORTING_REQUIRED[name]:
            payload = dict(SUPPORTING_SAMPLES[name])
            payload.pop(field)
            with pytest.raises(ValidationError):
                model.model_validate(payload)
        with pytest.raises(ValidationError):
            model.model_validate({**SUPPORTING_SAMPLES[name], "unexpected": 1})


def test_roundtrip():
    finding = Finding(
        severity="critical", file="app/x.py", line=3, issue="bug", suggestion="fix"
    )
    event = Event(
        type="smith.check.failed",
        actor="smith",
        tenant_id="t",
        project_id="p",
        run_id="r",
        correlation_id="c",
        payload={"nested": {"ok": False}},
        artifact_hash="abc",
    )
    verdict = ReviewVerdict(
        status="changes_required", findings=[finding], blocking_severities=["critical"]
    )
    evidence = EvidencePack(
        run_id="r",
        project_id="p",
        events=[event],
        artifacts=[{"path": "app/x.py", "hash": "abc"}],
        verdict=verdict,
        cost={"tokens": 10},
        latency_ms=42,
        hashes={"tests": "sha"},
    )
    expectation = ExpectationPack(
        demand_id="d",
        summary="sum",
        acceptance_criteria=[{"id": "AC-001"}],
        definition_of_done=["all tests pass"],
        policies={"language": "en"},
        contracts={"chunk_size": 500},
        risks=["none"],
    )
    plan = PlanDAG(
        nodes=[
            PlanNode(
                id="T-1",
                title="docs",
                tool="docs",
                depends_on=[],
                acceptance_checks=["exists"],
                params={"path": "README.md"},
            )
        ]
    )
    tool = ToolManifest(
        name="docs",
        version="1.0.0",
        entrypoint="python -m docs",
        description="docs tool",
        inputs={"path": "str"},
        outputs={"bytes": "int"},
        policy={"network": False},
        sandbox={"cpu": 1},
    )
    correction = CorrectionList(
        cycle=1,
        items=[
            CorrectionItem(
                id="C-1",
                owner_role="smith",
                target="app/x.py",
                change="fix",
                severity="high",
                acceptance_check="pytest",
                ac_id="AC-001",
            )
        ],
    )
    assembly = AssemblyVerdict(
        status="needs_human_decision",
        votes=[RoleVerdict(role="oracle", verdict="approved", findings=[])],
        correction_list=correction,
        unresolved=[finding],
        quorum_met=True,
        majority=True,
    )

    for instance in [
        finding,
        event,
        verdict,
        evidence,
        expectation,
        plan,
        tool,
        correction,
        assembly,
    ]:
        restored = type(instance).model_validate_json(instance.model_dump_json())
        assert restored == instance


def test_json_schema():
    for name, model in MODELS.items():
        first = model.model_json_schema()
        second = model.model_json_schema()
        assert first == second
        assert first.get("properties"), f"{name} sem properties no schema"
