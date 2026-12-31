"""Repositório externo de git/GitHub."""

from app.config import Settings, get_settings
from app.repositories.external.git_ops import GitProvider


class GitRepository:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def provider(self) -> GitProvider:
        from app.repositories.external.git_ops import get_git_provider

        return get_git_provider(self.settings)

    def create_repository(self, *, name: str, description: str, private: bool) -> str:
        return self.provider().create_repository(
            name=name, description=description, private=private
        )

    def close_pull_request(self, url: str) -> None:
        self.provider().close_pull_request(url)

    def merge_pull_request(self, url: str) -> dict:
        provider = self.provider()
        merge = getattr(provider, "merge_pull_request", None)
        if merge is None:
            return {"merged": False}
        return merge(url)
