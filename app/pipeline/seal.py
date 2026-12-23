"""Selo de testes: hash estável do conteúdo dos testes."""

import hashlib
import json


def tests_hash(tests: dict | None) -> str:
    files = (tests or {}).get("files", [])
    payload = json.dumps(
        sorted(
            (
                str(f.get("path", "")),
                str(f.get("content", "")),
                str(f.get("case_id", "")),
            )
            for f in files
        ),
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
