"""Stripe webhooks: assinatura e mapeamento para ações de billing."""

import hashlib
import hmac
import time
from dataclasses import dataclass


class StripeError(Exception):
    pass


@dataclass
class StripeAction:
    action: str
    company_id: str
    plan: str = ""
    credits: int = 0


def verify_stripe_signature(
    payload: bytes, header: str | None, secret: str, tolerance: int = 300
) -> bool:
    if not header or not secret:
        return False
    timestamp = None
    signatures: list[str] = []
    for part in header.split(","):
        key, _, value = part.partition("=")
        if key == "t":
            timestamp = value
        elif key == "v1":
            signatures.append(value)
    if timestamp is None or not signatures:
        return False
    try:
        moment = int(timestamp)
    except ValueError:
        return False
    if abs(time.time() - moment) > tolerance:
        return False
    expected = hmac.new(
        secret.encode(), f"{timestamp}.".encode() + payload, hashlib.sha256
    ).hexdigest()
    return any(hmac.compare_digest(expected, value) for value in signatures)


def _metadata(event: dict) -> dict:
    return (event.get("data") or {}).get("object", {}).get("metadata") or {}


def parse_event(event: dict) -> StripeAction | None:
    kind = event.get("type")
    obj = (event.get("data") or {}).get("object") or {}
    metadata = obj.get("metadata") or {}
    company_id = metadata.get("company_id")

    if kind == "checkout.session.completed":
        if not company_id:
            raise StripeError("metadata sem company_id")
        try:
            credits = int(metadata.get("credits", 0))
        except (TypeError, ValueError) as exc:
            raise StripeError("credits inválido") from exc
        return StripeAction(
            action="activate_plan",
            company_id=str(company_id),
            plan=str(metadata.get("plan", "starter")),
            credits=credits,
        )

    if kind == "invoice.paid":
        if not company_id:
            raise StripeError("metadata sem company_id")
        raw = metadata.get("credits", obj.get("amount_paid", 0))
        try:
            credits = int(raw)
        except (TypeError, ValueError) as exc:
            raise StripeError("credits inválido") from exc
        return StripeAction(
            action="add_credits", company_id=str(company_id), credits=credits
        )

    if kind == "customer.subscription.updated":
        if not company_id or not metadata.get("plan"):
            raise StripeError("metadata sem company_id/plan")
        return StripeAction(
            action="update_plan",
            company_id=str(company_id),
            plan=str(metadata["plan"]),
        )

    return None
