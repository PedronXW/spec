"""Repositório externo de clone/scan de repositório."""

from app.repositories.external.repo_scanner import ScanResult, scan_repo


class RepoScannerRepository:
    def scan(self, repo_url: str) -> ScanResult:
        return scan_repo(repo_url)
