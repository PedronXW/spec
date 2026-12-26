"""Gate de credenciais reais (F-058 operacional)."""

import os
import sys

REQUIRED = {
    "GITHUB_APP_ID": ("GITHUB_APP_ID",),
    "GITHUB_APP_PRIVATE_KEY": ("GITHUB_APP_PRIVATE_KEY",),
    "GITHUB_WEBHOOK_SECRET": ("GITHUB_WEBHOOK_SECRET",),
    "STRIPE_SECRET_KEY": ("STRIPE_SECRET_KEY",),
    "STRIPE_WEBHOOK_SECRET": ("STRIPE_WEBHOOK_SECRET",),
    "SUPABASE": ("SUPABASE_JWT_SECRET", "SUPABASE_JWKS_URL"),
    "LLM_PROVIDER": ("OPENROUTER_API_KEY", "OPENAI_API_KEY"),
    "JWT_SECRET": ("JWT_SECRET",),
    "DATABASE_URL": ("DATABASE_URL",),
    "CORS_ORIGINS": ("CORS_ORIGINS",),
}


def missing(env: dict) -> list[str]:
    return [
        label
        for label, alternatives in REQUIRED.items()
        if not any(env.get(name) for name in alternatives)
    ]


def main(env: dict | None = None) -> int:
    values = os.environ if env is None else env
    gaps = missing(values)
    for gap in gaps:
        print(f"missing: {gap}")
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
