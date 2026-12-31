"""AC-001: DockerSandboxProvider executa pytest em container isolado."""

import pytest
from requests.exceptions import ReadTimeout

from app.repositories.external.sandbox import DockerSandboxProvider


class _FakeContainer:
    def __init__(self, status=0, logs=b"1 passed\n", wait_error=None):
        self.status = status
        self._logs = logs
        self.wait_error = wait_error
        self.removed = False
        self.timeout = None
        self.logs_kwargs = {}

    def wait(self, timeout=None):
        self.timeout = timeout
        if self.wait_error is not None:
            raise self.wait_error
        return {"StatusCode": self.status}

    def logs(self, **kwargs):
        self.logs_kwargs = kwargs
        return self._logs

    def remove(self, force=False):
        self.removed = True


class _FakeContainers:
    def __init__(self):
        self.calls = []
        self.container = _FakeContainer()

    def run(self, image, command, **kwargs):
        self.calls.append((image, command, kwargs))
        return self.container


class _FakeClient:
    def __init__(self):
        self.containers = _FakeContainers()


def test_run_pytest_uses_isolated_container():
    client = _FakeClient()
    provider = DockerSandboxProvider(client=client, image="python:3.12-slim", timeout=30)

    with provider.prepare():
        ok, output = provider.run_pytest(["tests/test_x.py"])

    assert ok is True
    assert "1 passed" in output
    image, command, kwargs = client.containers.calls[0]
    assert image == "python:3.12-slim"
    assert command[:2] == ["sh", "-c"]
    assert "pytest" in command[2]
    assert "tests/test_x.py" in command[2]
    assert "pip install" in command[2]
    assert "[ -f pyproject.toml ]" in command[2]
    assert "pip install --quiet --disable-pip-version-check ." in command[2]
    assert kwargs["working_dir"] == "/work"
    assert kwargs["network_mode"] == "bridge"
    assert kwargs["detach"] is True
    assert kwargs["remove"] is False
    assert kwargs["cap_drop"] == ["ALL"]
    assert "no-new-privileges" in " ".join(kwargs["security_opt"])
    assert kwargs["pids_limit"] == 256
    assert kwargs["mem_limit"] == "2g"
    volume = list(kwargs["volumes"].values())[0]
    assert volume["bind"] == "/work" and volume["mode"] == "rw"
    assert client.containers.container.timeout == 30
    assert client.containers.container.logs_kwargs.get("tail") == 2000
    assert client.containers.container.removed is True


def test_run_pytest_uses_shared_volume_when_volumes_from_is_set():
    client = _FakeClient()
    provider = DockerSandboxProvider(client=client, volumes_from="demand-pipeline-worker")

    with provider.prepare() as workdir:
        ok, _ = provider.run_pytest(["tests/test_x.py"])

    assert ok is True
    _, _, kwargs = client.containers.calls[0]
    assert kwargs["volumes_from"] == ["demand-pipeline-worker"]
    assert "volumes" not in kwargs
    assert kwargs["working_dir"] == workdir


def test_run_pytest_returns_failure_on_nonzero_exit():
    client = _FakeClient()
    client.containers.container = _FakeContainer(status=1, logs=b"boom\n")
    provider = DockerSandboxProvider(client=client)

    with provider.prepare():
        ok, output = provider.run_pytest(["tests/test_x.py"])

    assert ok is False
    assert "boom" in output


def test_run_pytest_timeout_is_a_failure_not_fallback():
    client = _FakeClient()
    client.containers.container = _FakeContainer(wait_error=ReadTimeout("slow"))
    provider = DockerSandboxProvider(client=client)

    with provider.prepare():
        ok, output = provider.run_pytest(["tests/test_x.py"])

    assert ok is False
    assert "timeout" in output
    assert client.containers.container.removed is True


def test_run_pytest_rejects_option_like_paths():
    provider = DockerSandboxProvider(client=_FakeClient())
    with provider.prepare():
        with pytest.raises(ValueError):
            provider.run_pytest(["-p"])


def test_run_pytest_requires_prepared_workspace():
    provider = DockerSandboxProvider(client=_FakeClient())
    with pytest.raises(RuntimeError):
        provider.run_pytest(["tests/test_x.py"])
