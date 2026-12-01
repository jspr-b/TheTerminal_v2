"""Honest labels (PB0001 01/05): the app names the real source of a merchant's data and says when stock data is missing."""
import uuid

import pytest

from test_api import auth, client, db, do_import, shops  # noqa: F401  (fixtures)
from test_uci_load import CUSTOMERS, PRODUCTS, SALES


def source(client, shop):  # noqa: F811
    r = client.get(f"/merchants/{shop.merchant}/data-source", headers=auth(shop.user))
    assert r.status_code == 200, r.text
    return r.json()


def test_a_shopify_store_is_called_shopify_and_has_stock(client, shops, db):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    body = source(client, a)
    assert body["label"] == "Shopify" and body["has_stock"] is True


@pytest.fixture
def uci_shop(db, tmp_path):  # noqa: F811
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from uci_load import load_uci
    for name, text in (("products.csv", PRODUCTS), ("customers.csv", CUSTOMERS), ("sales.csv", SALES)):
        (tmp_path / name).write_text(text)
    m, u = uuid.uuid4(), uuid.uuid4()
    load_uci(db, tmp_path, m)
    db.execute("insert into auth.users (id, email) values (%s, %s)", (u, f"{u}@example.test"))
    db.execute("insert into merchant_users (merchant_id, user_id) values (%s, %s)", (m, u))
    yield type("Shop", (), {"merchant": m, "user": u})
    db.execute("delete from merchants where id = %s", (m,))
    db.execute("delete from auth.users where id = %s", (u,))


def test_uci_data_is_called_uci_and_has_no_stock(client, uci_shop):  # noqa: F811
    body = source(client, uci_shop)
    assert body["label"] == "UCI" and body["has_stock"] is False
    assert "UCI" in body["note"]


def test_stock_shows_as_unknown_not_zero_when_a_shop_has_no_stock_data(client, uci_shop):  # noqa: F811
    r = client.get(f"/merchants/{uci_shop.merchant}/products/overview", headers=auth(uci_shop.user))
    assert r.status_code == 200, r.text
    products = r.json()["products"]
    assert products and all(p["units"] is None for p in products)
    assert all(p["sellout"] is None for p in products)  # no sell-out risk without stock
    detail = client.get(f"/merchants/{uci_shop.merchant}/products/{products[0]['id']}", headers=auth(uci_shop.user)).json()
    assert detail["units"] is None and detail["sellout"] is None and all(v["units"] is None for v in detail["by_variant"])


def test_data_source_needs_access(client, shops):  # noqa: F811
    a, b = shops
    r = client.get(f"/merchants/{a.merchant}/data-source", headers=auth(b.user))
    assert r.status_code in (403, 404)
