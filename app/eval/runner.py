"""Harness de avaliação/replay (Smith determinístico)."""

from dataclasses import dataclass, field

from app.roles.smith_llm import review_artifacts


@dataclass
class EvalCase:
    name: str
    artifacts: list[dict]
    expected_status: str
    allowed_paths: list[str] | None = None


@dataclass
class EvalResult:
    name: str
    expected: str
    actual: str
    passed: bool


@dataclass
class EvalSummary:
    total: int = 0
    passed: int = 0
    rate: float = 0.0
    results: list[EvalResult] = field(default_factory=list)


def run_cases(cases: list[EvalCase], gateway=None) -> list[EvalResult]:
    results: list[EvalResult] = []
    for case in cases:
        verdict = review_artifacts(
            case.artifacts, gateway, allowed_paths=case.allowed_paths, stage="eval"
        )
        actual = "approved" if verdict.status == "approved" else "changes_required"
        results.append(
            EvalResult(
                name=case.name,
                expected=case.expected_status,
                actual=actual,
                passed=actual == case.expected_status,
            )
        )
    return results


def summary(results: list[EvalResult]) -> dict:
    total = len(results)
    passed = sum(1 for result in results if result.passed)
    return {
        "total": total,
        "passed": passed,
        "rate": (passed / total) if total else 0.0,
    }
