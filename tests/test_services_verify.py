"""F-016: serviços de verificação, build/compose e smoke no verify."""


from app.config import Settings
from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState
from app.repositories.external.sandbox_services import (
    ServiceStack,
    build_target_image,
    smoke_target,
    validate_compose,
)


class _Container:
    def __init__(self):
        self.removed = False

    def exec_run(self, command):
        return 0, b""

    def remove(self, force=False):
        self.removed = True


class _Network:
    name = "dp-net"

    def __init__(self):
        self.removed = False

    def remove(self):
        self.removed = True


class _Networks:
    def __init__(self):
        self.network = _Network()

    def create(self, *args, **kwargs):
        return self.network


class _Containers:
    def __init__(self):
        self.calls = []
        self.containers = []

    def run(self, image, command=None, **kwargs):
        container = _Container()
        self.calls.append((image, command, kwargs))
        self.containers.append(container)
        return container


class _Images:
    def __init__(self):
        self.build_kwargs = None

    def build(self, **kwargs):
        self.build_kwargs = kwargs


class _Client:
    def __init__(self):
        self.networks = _Networks()
        self.containers = _Containers()
        self.images = _Images()


def test_service_stack_starts_env_and_cleans():
    client = _Client()
    stack = ServiceStack(client).start()

    assert "DATABASE_URL" in stack.env
    assert "REDIS_URL" in stack.env
    assert stack.network_name == "dp-net"
    assert len(client.containers.calls) == 2

    stack.stop()
    assert client.networks.network.removed is True
    assert all(c.removed for c in client.containers.containers)


def test_build_and_compose(tmp_path):
    client = _Client()
    (tmp_path / "Dockerfile").write_text("FROM python:3.12-slim\n")
    (tmp_path / "docker-compose.yaml").write_text("services:\n  app: {}\n")

    ok, error = validate_compose(str(tmp_path))
    assert ok and error == ""
    tag, error = build_target_image(client, str(tmp_path), "img")
    assert tag == "img" and error == ""
    assert client.images.build_kwargs["tag"] == "img"


def test_validate_compose_rejects_missing_services(tmp_path):
    (tmp_path / "docker-compose.yaml").write_text("version: '3'\n")
    ok, error = validate_compose(str(tmp_path))
    assert ok is False and "services" in error


def test_smoke_target_runs_app_and_checker():
    client = _Client()
    ok, error = smoke_target(client, "img", "dp-net", {"DATABASE_URL": "x"})
    assert ok and error == ""
    assert client.containers.calls[0][0] == "img"
    assert client.containers.calls[1][0] == "python:3.12-slim"


def _state() -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        implementation={
            "files": [
                {"path": "app/__init__.py", "content": "# pkg\n"},
                {"path": "app/api/main.py", "content": "app = None\n"},
            ]
        },
        tests={
            "files": [
                {
                    "path": "tests/test_x.py",
                    "content": "def test_x():\n    assert True\n",
                    "ac_id": "1",
                }
            ]
        },
        status="tests_authored",
    )


def test_verify_starts_services_builds_and_smokes(monkeypatch):
    client = _Client()

    class FakeStack:
        def __init__(self, _client):
            self.network_name = "dp-net"
            self.env = {"DATABASE_URL": "db", "REDIS_URL": "redis"}
            self.started = False
            self.stopped = False

        def start(self):
            self.started = True
            return self

        def stop(self):
            self.stopped = True

    stacks = []

    def fake_stack(c):
        s = FakeStack(c)
        stacks.append(s)
        return s

    seen = {}

    def fake_run(self, paths, **kwargs):
        seen["paths"] = paths
        seen.update(kwargs)
        return True, "ok"

    monkeypatch.setattr(module, "ServiceStack", fake_stack)
    monkeypatch.setattr(module, "validate_compose", lambda tmp: (True, ""))
    monkeypatch.setattr(module, "build_target_image", lambda c, tmp, tag: ("img", ""))
    monkeypatch.setattr(module, "smoke_target", lambda c, img, net, env: (True, ""))
    monkeypatch.setattr(module, "get_settings", lambda: Settings(
        _env_file=None,
        sandbox_provider="docker",
        verify_services=True,
        verify_build=True,
        verify_smoke=True,
        verify_min_coverage=0.0,
    ))
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(module.DockerSandboxProvider, "_docker", lambda self: client)
    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", fake_run)

    results = module._build_results(_state())

    assert results[0]["status"] == "ok"
    assert stacks and stacks[0].started and stacks[0].stopped
    assert seen["network"] == "dp-net"
    assert seen["environment"]["DATABASE_URL"] == "db"
    assert seen["environment"]["OLLAMA_BASE_URL"] == "http://host.docker.internal:11434"
