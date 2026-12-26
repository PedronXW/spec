"""Assist mode: revisão Smith + sugestão de ferramentas."""

from dataclasses import dataclass, field

from app.contracts import ReviewVerdict
from app.roles.smith_llm import review_artifacts


class AssistError(Exception):
    pass


@dataclass
class AssistResult:
    verdict: ReviewVerdict
    suggested_tools: list[str] = field(default_factory=list)


def suggest_tools(artifacts: list[dict]) -> list[str]:
    tools: set[str] = set()
    for artifact in artifacts:
        path = str(artifact.get("path", ""))
        if path.endswith(".md"):
            tools.add("docs")
        if path.endswith(".py"):
            tools.update({"review", "tests"})
    return sorted(tools)


def assist(
    artifacts: list[dict],
    gateway=None,
    *,
    allowed_paths: list[str] | None = None,
) -> AssistResult:
    if not artifacts:
        raise AssistError("sem artefatos para assistir")
    verdict = review_artifacts(
        artifacts, gateway, allowed_paths=allowed_paths, stage="assist"
    )
    return AssistResult(verdict=verdict, suggested_tools=suggest_tools(artifacts))
