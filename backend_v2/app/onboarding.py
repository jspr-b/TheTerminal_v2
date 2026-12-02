"""Onboarding: store name -> Nango opens Shopify's "Allow" -> we create the shop, import it and (only with the owner's
OK) run Kumo. Tokens stay in Nango; we keep the connection id. Owner-approved flow: docs/mockups/onboarding.html."""
import logging
import re
from typing import Protocol
from uuid import UUID

import httpx

from .forecast import MAX_CALLS_PER_RUN, Forecaster, run_demand_forecast
from .importer import run_import
from .nango import RecordSource
from .ontology import OntologyService

log = logging.getLogger(__name__)

SHOPIFY_INTEGRATION = "shopify"  # Nango integration for client stores (OAuth with our Shopify app)
_SHOP = re.compile(r"^[a-z0-9][a-z0-9-]{1,58}[a-z0-9]$")


def normalize_shop(raw: str) -> str:
    """'My-Store.myshopify.com', 'https://my-store.myshopify.com/admin' -> 'my-store'. Anything else is refused."""
    s = (raw or "").strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = s.split("/", 1)[0]
    if s.endswith(".myshopify.com"):
        s = s[: -len(".myshopify.com")]
    if not _SHOP.match(s):
        raise ValueError("Not a Shopify store name")
    return s


class NangoAuth(Protocol):
    async def create_session(self, user_id: str, shop: str) -> dict: ...
    async def connection(self, connection_id: str) -> dict | None: ...


class NangoAuthClient:
    """Connect sessions (short-lived ticket for Nango's login window) and connection lookups. Never logs tokens."""

    def __init__(self, secret_key: str, host: str):
        self.secret_key, self.host = secret_key, host.rstrip("/")

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.secret_key}"}

    async def create_session(self, user_id: str, shop: str) -> dict:
        body = {"end_user": {"id": user_id}, "allowed_integrations": [SHOPIFY_INTEGRATION],
                "integrations_config_defaults": {SHOPIFY_INTEGRATION: {"connection_config": {"subdomain": shop}}}}
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{self.host}/connect/sessions", headers=self._headers(), json=body)
            r.raise_for_status()
            data = r.json().get("data") or {}
        return {"token": data["token"], "expires_at": data.get("expires_at")}

    async def connection(self, connection_id: str) -> dict | None:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.get(f"{self.host}/connections", headers=self._headers(), params={"connectionId": connection_id})
            r.raise_for_status()
            found = [x for x in (r.json().get("connections") or []) if x.get("connection_id") == connection_id]
            if not found:
                return None
            x = found[0]
            d = await c.get(f"{self.host}/connections/{connection_id}", headers=self._headers(),
                            params={"provider_config_key": x["provider_config_key"]})
            d.raise_for_status()
            detail = d.json()
        return {"integration": x["provider_config_key"], "end_user_id": ((x.get("end_user") or {}).get("id")),
                "shop": (detail.get("connection_config") or {}).get("subdomain")}


async def connect_shop(svc: OntologyService, user: UUID, connection_id: str, conn: dict, consent: bool) -> tuple[UUID, dict]:
    """Create (or reuse) the shop for a verified Shopify connection. Returns (merchant id, integration row)."""
    shop = normalize_shop(conn["shop"] or "")
    return await svc.onboard_shop(user, shop, connection_id, SHOPIFY_INTEGRATION, consent)


async def import_then_forecast(svc: OntologyService, source: RecordSource, kumo: Forecaster | None, merchant: UUID, integration: dict,
                               max_calls: int = MAX_CALLS_PER_RUN) -> None:
    """Background job after "Allow": copy the store in, then Kumo only if the owner said yes."""
    await run_import(svc, source, merchant, integration)
    if kumo is not None and await svc.kumo_consent(merchant):
        await run_demand_forecast(svc, kumo, merchant, trigger="sync_done", max_calls=max_calls)
