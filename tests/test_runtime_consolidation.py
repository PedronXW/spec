"""F-064: scanner/preview consolidados."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "app" / "repositories" / "external"


def test_scanner_consolidated():
    assert not (EXT / "scanner.py").exists()
    from app.repositories.external.repo_scanner import RepoScannerRepository, scan_repo

    assert RepoScannerRepository and scan_repo


def test_preview_consolidated():
    assert not (EXT / "preview_base.py").exists()
    assert not (EXT / "preview_local.py").exists()
    from app.repositories.external.preview import (
        LocalPreviewProvider,
        PreviewProvider,
        PreviewRepository,
    )

    assert issubclass(LocalPreviewProvider, PreviewProvider)
    assert PreviewRepository


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-064-runtime-consolidation.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004"):
        assert ac in content
