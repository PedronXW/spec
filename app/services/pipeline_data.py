"""Serviços de dados usados pelos nós do pipeline (sem DB nos nós)."""

from app.db.uow import UnitOfWork


def project_info(project_id: str) -> dict:
    with UnitOfWork() as uow:
        project = uow.projects.get_by_id(project_id)
        if project is None:
            return {"name": project_id, "type": "dev", "repo_url": None}
        return {"name": project.name, "type": project.type, "repo_url": project.repo_url}


def load_knowledge(project_id: str, company_id: str, demand_type: str) -> dict:
    with UnitOfWork() as uow:
        config = uow.projects.get_config(project_id)
        index = uow.projects.get_knowledge_index(project_id)
        rules = (config.types or {}).get(demand_type, {}) if config is not None else {}
        index_data = None
        if index is not None:
            index_data = {"files": index.files or [], "metadata": index.meta or {}}
        if config is not None and config.review_slugs is not None:
            review_slugs = config.review_slugs
        else:
            review_slugs = uow.review_types.list_slugs(company_id, enabled_only=True)
        return {
            "index": index_data,
            "review_slugs": review_slugs,
            "rules": rules,
            "require_spec_approval": bool(config.require_spec_approval)
            if config is not None
            else False,
            "artifact_language": (config.artifact_language or "en")
            if config is not None
            else "en",
            "capabilities": (config.capabilities or {}) if config is not None else {},
        }


def review_types(company_id: str, kind: str, knowledge: dict) -> list[dict]:
    with UnitOfWork() as uow:
        repo = uow.review_types
        slugs = knowledge.get("review_slugs")
        if slugs is None:
            slugs = repo.list_slugs(company_id, enabled_only=True)
        if kind == "code" and not slugs:
            enabled = set(repo.list_slugs(company_id, enabled_only=True))
            slugs = [
                slug
                for slug in ("security", "correctness", "tests", "quality")
                if slug in enabled
            ]
        slugs = list(slugs)
        rules = knowledge.get("rules") or {}
        if kind == "code" and rules.get("requires_product_design_review"):
            enabled = set(repo.list_slugs(company_id, enabled_only=True))
            for slug in ("product", "design"):
                if slug in enabled and slug not in slugs:
                    slugs.append(slug)
        by_slug = {rt.slug: rt for rt in repo.list_all(company_id)}
        seen: set[str] = set()
        selected: list[dict] = []
        for slug in slugs:
            rt = by_slug.get(slug)
            if rt is not None and rt.enabled and slug not in seen:
                seen.add(slug)
                selected.append(
                    {
                        "slug": rt.slug,
                        "name": rt.name,
                        "prompt": rt.prompt,
                        "blocking_severities": list(rt.blocking_severities or []),
                        "model": rt.model,
                        "temperature": rt.temperature,
                    }
                )
        return selected


def update_status(demand_id: str, status: str, **fields) -> None:
    with UnitOfWork() as uow:
        demand = uow.demands.get_by_id(demand_id)
        if demand is None:
            return
        for key, value in fields.items():
            setattr(demand, key, value)
        demand.status = status
        history = list(demand.status_history or [])
        history.append(status)
        demand.status_history = history
        uow.commit()
