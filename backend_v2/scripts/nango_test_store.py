"""Adds the owner's Shopify test store (connected in the Nango dashboard) as its own shop in the local demo, and
imports it through the app's real importer (app/importer.py, the same path a client's store will take).

Run by scripts/dev_demo.sh when NANGO_SECRET_KEY is set in .env; safe to run again. Nothing is sent to NVIDIA.
The Nango key is read from .env and never printed.
"""
import asyncio
import sys
import uuid
from pathlib import Path

import httpx
import psycopg
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.importer import run_import  # noqa: E402
from app.nango import NangoClient  # noqa: E402
from app.ontology import OntologyService  # noqa: E402

DB = "postgresql://postgres@127.0.0.1:54332/terminal_demo"
MERCHANT = uuid.UUID(int=4)
DEMO_USER = uuid.UUID(int=2)
INTEGRATION = "shopify-cc"
HOST = "https://api.nango.dev"


def key() -> str | None:
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("NANGO_SECRET_KEY="):
            return line.split("=", 1)[1].strip() or None
    return None


async def main() -> None:
    k = key()
    if not k:
        print("No Nango key: skipping the Shopify test store.")
        return
    async with httpx.AsyncClient(timeout=30) as c:
        conns = (await c.get(f"{HOST}/connections", headers={"Authorization": f"Bearer {k}"})).json()
    conns = [x for x in (conns.get("connections") or conns.get("data") or []) if x.get("provider_config_key") == INTEGRATION]
    if not conns:
        print("No Shopify store connected in Nango yet.")
        return
    conn_id = conns[0]["connection_id"]
    async with httpx.AsyncClient(timeout=30) as c:
        detail = (await c.get(f"{HOST}/connections/{conn_id}", headers={"Authorization": f"Bearer {k}"},
                              params={"provider_config_key": INTEGRATION})).json()
    shop = (detail.get("connection_config") or {}).get("subdomain") or "your store"
    with psycopg.connect(DB, autocommit=True) as db:
        db.execute("insert into merchants (id, name, status, currency, shop_domain) values (%s, %s, 'active', 'EUR', %s) "
                   "on conflict (id) do update set shop_domain = excluded.shop_domain",
                   (MERCHANT, f"Your Shopify test store ({shop}.myshopify.com, via Nango)", shop))
        db.execute("insert into merchant_users (merchant_id, user_id) values (%s, %s) on conflict do nothing", (MERCHANT, DEMO_USER))
        row = db.execute(
            """insert into merchant_integrations (merchant_id, provider, nango_connection_id, nango_integration_id, status, account_label, connected_at)
               values (%s, 'shopify', %s, %s, 'connected', %s, now())
               on conflict (merchant_id, provider, nango_connection_id) do update set account_label = excluded.account_label
               returning id, provider, nango_connection_id, nango_integration_id""",
            (MERCHANT, conn_id, INTEGRATION, f"{shop}.myshopify.com")).fetchone()
    integration = {"id": row[0], "provider": row[1], "nango_connection_id": row[2], "nango_integration_id": row[3]}
    pool = AsyncConnectionPool(DB, open=False, kwargs={"row_factory": dict_row})
    await pool.open()
    try:
        await run_import(OntologyService(pool), NangoClient(k, HOST), MERCHANT, integration)
    finally:
        await pool.close()
    with psycopg.connect(DB) as db:
        status, err = db.execute("select status, last_error from merchant_integrations where id = %s", (integration["id"],)).fetchone()
        counts = {t: db.execute(f"select count(*) from {t} where merchant_id = %s", (MERCHANT,)).fetchone()[0]
                  for t in ("locations", "products", "product_variants", "inventory_levels", "customers", "orders")}
    print(f"Shopify test store {shop}: import {status}{' (' + err + ')' if err else ''}; {counts}")


if __name__ == "__main__":
    asyncio.run(main())
