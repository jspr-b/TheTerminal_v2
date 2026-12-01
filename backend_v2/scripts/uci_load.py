"""Load the UCI Online Retail II shop as a demo merchant (PB0001 01/01).

Real shop behaviour, not a Shopify customer: everything is stored with source "uci" and the merchant name says so.
Licence: CC BY 4.0, Chen, D. (2012), https://doi.org/10.24432/C5CG6D (experiments/kumo_test/data/clean/DATA_CARD.md).

What is and is not in the data (nothing is made up to fill gaps):
- products, invoices (orders), order lines, customers with their country.
- No stock levels, no ship city or address, no product types: those stay empty.
- Dates are moved forward by whole days so the last sales day is yesterday; gaps and weekdays-of-gap stay.
Ids are derived from the UCI ids, so running it again adds nothing (and so does not move the dates again:
dev_demo.sh starts from a fresh database each time).

Usage (local database only): DATABASE_URL=... python scripts/uci_load.py [data_dir]
"""
from __future__ import annotations

import csv
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

NAME = "UCI Online Retail II (real UK online shop, CC BY 4.0, dates moved to end yesterday)"
SOURCE = "uci"
DEFAULT_DIR = Path(__file__).resolve().parents[2] / "experiments" / "kumo_test" / "data" / "clean"


def _id(merchant_id: uuid.UUID, kind: str, external: str) -> uuid.UUID:
    return uuid.uuid5(merchant_id, f"{kind}:{external}")


def _title(description: str) -> str:
    return " ".join(w.capitalize() for w in description.split()) or "Product"


def load_uci(conn, data_dir: Path, merchant_id: uuid.UUID, today: date | None = None) -> dict[str, int]:
    """Load the three cleaned CSVs into merchant_id. conn: a psycopg connection. Returns rows read per table."""
    data_dir = Path(data_dir)
    today = today or datetime.now(timezone.utc).date()
    with open(data_dir / "sales.csv", newline="") as f:
        sales = list(csv.DictReader(f))
    last = max(date.fromisoformat(r["date"]) for r in sales)
    shift = (today - timedelta(days=1)) - last
    moved = lambda ts: datetime.fromisoformat(ts).replace(tzinfo=timezone.utc) + shift  # noqa: E731

    m = merchant_id
    conn.execute("insert into merchants (id, name, status, currency) values (%s, %s, 'active', 'GBP') "
                 "on conflict (id) do update set name = excluded.name", (m, NAME))
    conn.execute("""insert into locations (id, merchant_id, source, external_id, name, kind, country)
                    values (%s, %s, %s, 'uk', 'UK warehouse (city not in the data)', 'warehouse', 'United Kingdom')
                    on conflict (merchant_id, source, external_id) do nothing""", (_id(m, "location", "uk"), m, SOURCE))

    with open(data_dir / "products.csv", newline="") as f:
        products = list(csv.DictReader(f))
    with open(data_dir / "customers.csv", newline="") as f:
        customers = list(csv.DictReader(f))
    last_price: dict[str, str] = {}
    for r in sales:
        last_price[r["product_id"]] = r["price"]

    orders: dict[str, dict] = {}
    for r in sales:
        o = orders.setdefault(r["invoice"], {"customer": r["customer_id"] or None, "country": r["country"], "ts": r["ts"], "total": 0.0})
        o["total"] += float(r["qty"]) * float(r["price"])

    with conn.transaction():
        _copy_upsert(conn, "products", ["id", "merchant_id", "source", "external_id", "title", "status"],
                     ((_id(m, "product", p["product_id"]), m, SOURCE, p["product_id"], _title(p["description"]), "active") for p in products))
        _copy_upsert(conn, "product_variants", ["id", "merchant_id", "source", "external_id", "product_id", "title", "sku", "price"],
                     ((_id(m, "variant", p["product_id"]), m, SOURCE, p["product_id"], _id(m, "product", p["product_id"]), "Default",
                       p["product_id"], last_price.get(p["product_id"])) for p in products))
        _copy_upsert(conn, "customers", ["id", "merchant_id", "source", "external_id", "country"],
                     ((_id(m, "customer", c["customer_id"]), m, SOURCE, c["customer_id"], c["country"]) for c in customers))
        _copy_upsert(conn, "orders", ["id", "merchant_id", "source", "external_id", "customer_id", "ordered_at", "total", "currency", "ship_country"],
                     ((_id(m, "order", inv), m, SOURCE, inv, _id(m, "customer", o["customer"]) if o["customer"] else None,
                       moved(o["ts"]), round(o["total"], 4), "GBP", o["country"]) for inv, o in orders.items()))
        seen: dict[str, int] = {}
        lines = []
        for r in sales:
            k = seen.get(r["invoice"], 0)
            seen[r["invoice"]] = k + 1
            ext = f"{r['invoice']}-{k}"
            lines.append((_id(m, "line", ext), m, SOURCE, ext, _id(m, "order", r["invoice"]), _id(m, "product", r["product_id"]),
                          _id(m, "variant", r["product_id"]), int(r["qty"]), r["price"], moved(r["ts"])))
        _copy_upsert(conn, "order_lines", ["id", "merchant_id", "source", "external_id", "order_id", "product_id", "variant_id", "quantity", "price", "ordered_at"], lines)
    return {"products": len(products), "customers": len(customers), "orders": len(orders), "order_lines": len(sales)}


def _copy_upsert(conn, table: str, columns: list[str], rows) -> None:
    """COPY into a temporary table, then insert what is new. Fast for a million rows, and safe to re-run."""
    tmp = f"tmp_{table}"
    conn.execute(f"create temporary table {tmp} (like {table} including defaults) on commit drop")
    with conn.cursor().copy(f"copy {tmp} ({', '.join(columns)}) from stdin") as cp:
        for row in rows:
            cp.write_row(row)
    cols = ", ".join(columns)
    conn.execute(f"insert into {table} ({cols}) select {cols} from {tmp} on conflict (merchant_id, source, external_id) do nothing")


if __name__ == "__main__":
    import psycopg

    from urllib.parse import urlparse

    url = os.environ["DATABASE_URL"]
    if urlparse(url).hostname not in ("127.0.0.1", "localhost"):
        raise SystemExit("uci_load only writes to a local database")
    merchant = uuid.UUID(os.environ.get("UCI_MERCHANT", str(uuid.UUID(int=3))))
    with psycopg.connect(url, autocommit=True) as c:
        print(load_uci(c, Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DIR, merchant))
