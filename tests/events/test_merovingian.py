"""F-018: Merovingian event store (serviço)."""

from app.db.models import Organization, Project
from app.db.session import SessionLocal
from app.domain.contracts import Event
from app.services import event_store as service


def _setup():
    with SessionLocal() as db:
        company = Organization(name="Acme", slug="acme")
        other = Organization(name="Other", slug="other")
        db.add_all([company, other])
        db.flush()
        p1 = Project(company_id=company.id, name="P1", repo_url="local://p1")
        p2 = Project(company_id=company.id, name="P2", repo_url="local://p2")
        p3 = Project(company_id=other.id, name="P3", repo_url="local://p3")
        db.add_all([p1, p2, p3])
        db.commit()
        return company.id, other.id, p1.id, p2.id, p3.id


def _event(**overrides) -> Event:
    payload = {
        "type": "run.started",
        "actor": "oracle",
        "tenant_id": "t",
        "project_id": "p",
        "run_id": "r1",
    }
    payload.update(overrides)
    return Event(**payload)


def test_append_persists_ordered():
    company_id, _, project_id, _, _ = _setup()
    with SessionLocal() as db:
        first = service.append_event(
            db, company_id=company_id, project_id=project_id, event=_event()
        )
        second = service.append_event(
            db,
            company_id=company_id,
            project_id=project_id,
            event=_event(type="run.completed"),
        )
        assert first.seq < second.seq
        assert first.company_id == company_id
        assert first.project_id == project_id
        assert first.run_id == "r1"

        rows = service.list_events(db, company_id=company_id, project_id=project_id)
        assert [row.id for row in rows] == [first.id, second.id]


def test_idempotency_key_dedupes():
    company_id, _, project_id, _, _ = _setup()
    with SessionLocal() as db:
        first = service.append_event(
            db,
            company_id=company_id,
            project_id=project_id,
            event=_event(),
            idempotency_key="run-start",
        )
        again = service.append_event(
            db,
            company_id=company_id,
            project_id=project_id,
            event=_event(),
            idempotency_key="run-start",
        )
        assert again.id == first.id
        rows = service.list_events(db, company_id=company_id, project_id=project_id)
        assert len(rows) == 1


def test_list_filters_and_tenant_isolation():
    company_id, other_id, p1, p2, p3 = _setup()
    with SessionLocal() as db:
        service.append_event(
            db,
            company_id=company_id,
            project_id=p1,
            event=_event(run_id="r1", correlation_id="c1"),
        )
        service.append_event(
            db,
            company_id=company_id,
            project_id=p1,
            event=_event(type="run.completed", run_id="r2", correlation_id="c2"),
        )
        service.append_event(
            db,
            company_id=company_id,
            project_id=p2,
            event=_event(run_id="r1", correlation_id="c1"),
        )
        service.append_event(
            db,
            company_id=other_id,
            project_id=p3,
            event=_event(run_id="r1", correlation_id="c1"),
        )

        assert len(service.list_events(db, company_id=company_id, project_id=p1)) == 2
        run_rows = service.list_events(
            db, company_id=company_id, project_id=p1, run_id="r1"
        )
        assert len(run_rows) == 1
        corr_rows = service.list_events(
            db, company_id=company_id, project_id=p1, correlation_id="c2"
        )
        assert len(corr_rows) == 1
        assert service.list_events(db, company_id=other_id, project_id=p1) == []


def test_replay_and_evidence_pack():
    company_id, _, project_id, _, _ = _setup()
    with SessionLocal() as db:
        service.append_event(
            db,
            company_id=company_id,
            project_id=project_id,
            event=_event(
                type="neo.artifact.produced",
                payload={"artifact": {"path": "app/x.py", "hash": "h1"}},
                artifact_hash="h1",
            ),
        )
        service.append_event(
            db,
            company_id=company_id,
            project_id=project_id,
            event=_event(
                type="assembly.verdict",
                payload={
                    "verdict": {
                        "status": "approved",
                        "findings": [],
                        "blocking_severities": [],
                    }
                },
            ),
        )

        replayed = service.replay_events(
            db, company_id=company_id, project_id=project_id, run_id="r1"
        )
        assert [event.type for event in replayed] == [
            "neo.artifact.produced",
            "assembly.verdict",
        ]

        pack = service.build_evidence_pack(
            db, company_id=company_id, project_id=project_id, run_id="r1"
        )
        assert len(pack.events) == 2
        assert pack.artifacts == [{"path": "app/x.py", "hash": "h1"}]
        assert pack.verdict is not None and pack.verdict.status == "approved"
        assert pack.hashes == {"app/x.py": "h1"}


def test_replay_and_evidence_beyond_page_limit():
    company_id, _, project_id, _, _ = _setup()
    with SessionLocal() as db:
        for index in range(150):
            payload = (
                {"artifact": {"path": f"f{index}.py", "hash": "h"}}
                if index == 149
                else {}
            )
            service.append_event(
                db,
                company_id=company_id,
                project_id=project_id,
                event=_event(type=f"e{index}", payload=payload),
            )

        assert (
            len(
                service.replay_events(
                    db, company_id=company_id, project_id=project_id, run_id="r1"
                )
            )
            == 150
        )
        pack = service.build_evidence_pack(
            db, company_id=company_id, project_id=project_id, run_id="r1"
        )
        assert len(pack.events) == 150
        assert pack.artifacts == [{"path": "f149.py", "hash": "h"}]


def test_idempotency_integrity_error_path(monkeypatch):
    company_id, _, project_id, _, _ = _setup()
    with SessionLocal() as db:
        first = service.append_event(
            db,
            company_id=company_id,
            project_id=project_id,
            event=_event(),
            idempotency_key="race",
        )
        original = service._find_idempotent
        calls = {"n": 0}

        def fake(db_, company, project, key):
            calls["n"] += 1
            if calls["n"] == 1:
                return None
            return original(db_, company, project, key)

        monkeypatch.setattr(service, "_find_idempotent", fake)
        again = service.append_event(
            db,
            company_id=company_id,
            project_id=project_id,
            event=_event(),
            idempotency_key="race",
        )
        assert again.id == first.id
        assert len(service.list_events(db, company_id=company_id, project_id=project_id)) == 1
