"""Repositório externo de clone/scan de repositório."""

from app.projects.scanner import ScanResult, scan_repo


class RepoScannerRepository:
    def scan(self, repo_url: str) -> ScanResult:
        return scan_repo(repo_url)
