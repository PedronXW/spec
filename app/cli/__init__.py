"""CLI v1: consulta de contexto e evidência via API."""

import argparse
import json
import os
import sys

import httpx

DEFAULT_BASE = "http://localhost:8000"


def whoami(
    token: str, base_url: str = DEFAULT_BASE, client: httpx.Client | None = None
) -> dict:
    http = client or httpx.Client(timeout=30)
    response = http.get(
        f"{base_url.rstrip('/')}/tokens/whoami",
        headers={"Authorization": f"Bearer {token}"},
    )
    response.raise_for_status()
    return response.json()


def list_events(
    project_id: str,
    token: str,
    *,
    run_id: str | None = None,
    correlation_id: str | None = None,
    limit: int = 100,
    base_url: str = DEFAULT_BASE,
    client: httpx.Client | None = None,
) -> list[dict]:
    params: dict = {"limit": limit}
    if run_id:
        params["run_id"] = run_id
    if correlation_id:
        params["correlation_id"] = correlation_id
    http = client or httpx.Client(timeout=30)
    response = http.get(
        f"{base_url.rstrip('/')}/projects/{project_id}/events",
        headers={"Authorization": f"Bearer {token}"},
        params=params,
    )
    response.raise_for_status()
    return response.json()


def evidence(
    project_id: str,
    run_id: str,
    token: str,
    *,
    base_url: str = DEFAULT_BASE,
    client: httpx.Client | None = None,
) -> dict:
    http = client or httpx.Client(timeout=30)
    response = http.get(
        f"{base_url.rstrip('/')}/projects/{project_id}/runs/{run_id}/evidence",
        headers={"Authorization": f"Bearer {token}"},
    )
    response.raise_for_status()
    return response.json()


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--token", default=None)
    parser.add_argument("--base", default=None)


def main(
    argv: list[str] | None = None,
    client: httpx.Client | None = None,
    env: dict | None = None,
) -> int:
    env = os.environ if env is None else env
    parser = argparse.ArgumentParser(prog="dp")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("whoami")
    _common(p)

    p = sub.add_parser("events")
    _common(p)
    p.add_argument("--project", required=True)
    p.add_argument("--run", default=None)
    p.add_argument("--correlation", default=None)
    p.add_argument("--limit", type=int, default=100)

    p = sub.add_parser("evidence")
    _common(p)
    p.add_argument("--project", required=True)
    p.add_argument("--run", required=True)

    try:
        args = parser.parse_args([] if argv is None else argv)
    except SystemExit:
        return 2

    token = args.token or env.get("DP_TOKEN")
    base = args.base or env.get("DP_BASE_URL") or DEFAULT_BASE
    if not token:
        sys.stderr.write("token ausente (DP_TOKEN ou --token)\n")
        return 2

    try:
        if args.command == "whoami":
            data = whoami(token, base_url=base, client=client)
        elif args.command == "events":
            data = list_events(
                args.project,
                token,
                run_id=args.run,
                correlation_id=args.correlation,
                limit=args.limit,
                base_url=base,
                client=client,
            )
        else:
            data = evidence(
                args.project, args.run, token, base_url=base, client=client
            )
    except httpx.HTTPError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(json.dumps(data, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
