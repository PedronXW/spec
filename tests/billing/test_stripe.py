"""F-041: Stripe webhook billing."""

import hashlib
import hmac
import json
import time

import pytest

from app.billing.stripe import (
    StripeError,
    parse_event,
    verify_stripe_signature,
)


def _sign(body: bytes, secret: str = "whsec", timestamp: int | None = None) -> str:
    ts = int(time.time()) if timestamp is None else timestamp
    sig = hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def test_signature():
    body = b'{"ok":1}'
    assert verify_stripe_signature(body, _sign(body), "whsec") is True
    assert verify_stripe_signature(body, _sign(body, "other"), "whsec") is False
    old = _sign(body, timestamp=int(time.time()) - 3600)
    assert verify_stripe_signature(body, old, "whsec") is False


def _event(kind: str, metadata: dict, **extra) -> dict:
    return {
        "type": kind,
        "data": {"object": {"metadata": metadata, **extra}},
    }


def test_checkout():
    action = parse_event(
        _event(
            "checkout.session.completed",
            {"company_id": "c", "plan": "pro", "credits": "500"},
        )
    )
    assert action is not None
    assert action.action == "activate_plan"
    assert action.company_id == "c"
    assert action.plan == "pro"
    assert action.credits == 500


def test_invoice_and_subscription():
    invoice = parse_event(
        _event("invoice.paid", {"company_id": "c", "credits": "50"})
    )
    assert invoice is not None and invoice.action == "add_credits" and invoice.credits == 50

    sub = parse_event(
        _event("customer.subscription.updated", {"company_id": "c", "plan": "starter"})
    )
    assert sub is not None and sub.action == "update_plan" and sub.plan == "starter"
    assert parse_event(_event("unknown", {})) is None


def test_invalid_metadata():
    with pytest.raises(StripeError):
        parse_event(_event("checkout.session.completed", {"plan": "pro"}))
    with pytest.raises(StripeError):
        parse_event(_event("invoice.paid", {"company_id": "c", "credits": "x"}))
