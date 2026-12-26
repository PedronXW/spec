"""F-045: Stripe checkout/portal."""

import json

import httpx
import pytest

from app.billing.checkout import StripeCheckoutClient
from app.billing.stripe import StripeError
from app.config.settings import Settings


def _settings(key="sk_test") -> Settings:
    return Settings(_env_file=None, stripe_secret_key=key)


def test_checkout_session():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"id": "cs_1"})

    client = StripeCheckoutClient(
        _settings(), http=httpx.Client(transport=httpx.MockTransport(handler))
    )
    out = client.create_checkout_session(
        company_id="c1",
        plan="pro",
        price_id="price_1",
        success_url="https://ok",
        cancel_url="https://cancel",
    )
    assert out["id"] == "cs_1"
    request = seen[0]
    assert request.url.path == "/v1/checkout/sessions"
    assert request.headers["authorization"] == "Bearer sk_test"
    body = json.loads(request.content)
    assert body["mode"] == "subscription"
    assert body["line_items"][0]["price"] == "price_1"
    assert body["metadata"] == {"company_id": "c1", "plan": "pro"}
    assert body["client_reference_id"] == "c1"
    assert body["success_url"] == "https://ok"
    assert body["cancel_url"] == "https://cancel"


def test_portal_session():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"url": "https://portal"})

    client = StripeCheckoutClient(
        _settings(), http=httpx.Client(transport=httpx.MockTransport(handler))
    )
    out = client.create_portal_session(
        customer_id="cus_1", return_url="https://back"
    )
    assert out["url"] == "https://portal"
    request = seen[0]
    assert request.url.path == "/v1/billing_portal/sessions"
    body = json.loads(request.content)
    assert body == {"customer": "cus_1", "return_url": "https://back"}


def test_missing_key():
    client = StripeCheckoutClient(_settings(key=""))
    with pytest.raises(StripeError):
        client.create_checkout_session(
            company_id="c1",
            plan="pro",
            price_id="price_1",
            success_url="https://ok",
            cancel_url="https://cancel",
        )
