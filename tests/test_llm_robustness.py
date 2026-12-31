"""Robustez do LLM: orçamento de saída configurável e fallback em saída inválida."""

import pytest
from pydantic import BaseModel

from app.config import Settings
from app.repositories.external.llm_client import LLMService, LLMUnavailableError


class _Out(BaseModel):
    value: int


def test_output_budget_default_is_1500():
    assert Settings(_env_file=None).llm_max_output_tokens == 1500


def test_output_budget_reads_env(monkeypatch):
    monkeypatch.setenv("LLM_MAX_OUTPUT_TOKENS", "8192")
    assert Settings(_env_file=None).llm_max_output_tokens == 8192


class _BrokenModel:
    def with_structured_output(self, *_args, **_kwargs):
        return self

    def invoke(self, *_args, **_kwargs):
        raise RuntimeError("parser boom")


def test_parser_failure_becomes_llm_unavailable(monkeypatch):
    service = LLMService(settings=Settings(_env_file=None))
    monkeypatch.setattr(service, "_chat", lambda: _BrokenModel())
    with pytest.raises(LLMUnavailableError):
        service.structured_output(_Out, "prompt")
