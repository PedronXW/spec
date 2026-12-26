"""Stripe checkout e billing portal (REST via httpx)."""

import httpx

from app.billing.stripe import StripeError
from app.config.settings import Settings

API_URL = "https://api.stripe.com"


class StripeCheckoutClient:
    def __init__(self, settings: Settings, http: httpx.Client | None = None) -> None:
        self.settings = settings
        self.http = http or httpx.Client(timeout=settings.llm_timeout_seconds)

    def _headers(self) -> dict:
        if not self.settings.stripe_secret_key:
            raise StripeError("stripe_secret_key não configurada")
        return {"Authorization": f"Bearer {self.settings.stripe_secret_key}"}

    def _post(self, path: str, body: dict) -> dict:
        response = self.http.post(
            f"{API_URL}{path}", headers=self._headers(), json=body
        )
        if response.status_code >= 400:
            raise StripeError(f"stripe respondeu {response.status_code}")
        return response.json()

    def create_checkout_session(
        self,
        *,
        company_id: str,
        plan: str,
        price_id: str,
        success_url: str,
        cancel_url: str,
    ) -> dict:
        return self._post(
            "/v1/checkout/sessions",
            {
                "mode": "subscription",
                "line_items": [{"price": price_id, "quantity": 1}],
                "client_reference_id": company_id,
                "metadata": {"company_id": company_id, "plan": plan},
                "success_url": success_url,
                "cancel_url": cancel_url,
            },
        )

    def create_portal_session(self, *, customer_id: str, return_url: str) -> dict:
        return self._post(
            "/v1/billing_portal/sessions",
            {"customer": customer_id, "return_url": return_url},
        )
