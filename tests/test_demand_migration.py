"""AC-005: migração de colunas idempotente e no-op fora do Postgres."""

from types import SimpleNamespace

from app.db.session import DEMAND_COLUMNS_SQL, ensure_postgres_columns


class _FakeConn:
    def __init__(self):
        self.statements = []

    def execute(self, statement):
        self.statements.append(str(statement))


class _FakeBegin:
    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        return self.conn

    def __exit__(self, *args):
        return False


class _FakeEngine:
    def __init__(self, name):
        self.dialect = SimpleNamespace(name=name)
        self.conn = _FakeConn()
        self.begin_called = False

    def begin(self):
        self.begin_called = True
        return _FakeBegin(self.conn)


def test_demand_columns_sql():
    joined = " ".join(DEMAND_COLUMNS_SQL).lower()
    assert "target_files" in joined
    assert "kind" in joined
    assert "depends_on" in joined
    assert "blocked_reason" in joined
    assert "spec" in joined
    assert "test_seal" in joined
    assert "if not exists" in joined


def test_executes_statements_on_postgres():
    engine = _FakeEngine("postgresql")

    ensure_postgres_columns(engine)

    assert len(engine.conn.statements) == 11
    assert "target_files" in engine.conn.statements[0]
    assert "kind" in engine.conn.statements[1]
    assert "depends_on" in engine.conn.statements[2]
    assert "blocked_reason" in engine.conn.statements[3]
    assert "spec" in engine.conn.statements[4]
    assert "spec_approved" in engine.conn.statements[5]
    assert "test_seal" in engine.conn.statements[6]
    assert "red_evidence" in engine.conn.statements[7]
    assert "require_spec_approval" in engine.conn.statements[8]
    assert "artifact_language" in engine.conn.statements[9]
    assert "capabilities" in engine.conn.statements[10]


def test_noop_sqlite():
    engine = _FakeEngine("sqlite")

    ensure_postgres_columns(engine)

    assert engine.begin_called is False
