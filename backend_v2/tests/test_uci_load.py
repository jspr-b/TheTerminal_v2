"""UCI Online Retail II as a demo shop (PB0001 01/01): real shop behaviour, honestly labelled, safe to re-run."""
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

import pytest

from test_api import db  # noqa: F401  (fixture)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from uci_load import load_uci  # noqa: E402

PRODUCTS = "product_id,description\n10002,INFLATABLE POLITICAL GLOBE\n21232,STRAWBERRY CERAMIC TRINKET BOX\n22423,REGENCY CAKESTAND 3 TIER\n"
CUSTOMERS = "customer_id,country,first_order\n13085,United Kingdom,2011-11-01\n12347,Iceland,2011-11-20\n"
SALES = """invoice,product_id,customer_id,country,ts,date,qty,price
500001,21232,13085,United Kingdom,2011-11-01 07:45:00,2011-11-01,24,1.25
500001,22423,13085,United Kingdom,2011-11-01 07:45:00,2011-11-01,2,12.75
500002,10002,,United Kingdom,2011-11-20 10:00:00,2011-11-20,1,0.85
500003,21232,12347,Iceland,2011-12-09 12:50:00,2011-12-09,12,1.25
"""


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "products.csv").write_text(PRODUCTS)
    (tmp_path / "customers.csv").write_text(CUSTOMERS)
    (tmp_path / "sales.csv").write_text(SALES)
    return tmp_path


@pytest.fixture
def merchant(db):  # noqa: F811
    m = uuid.uuid4()
    yield m
    db.execute("delete from merchants where id = %s", (m,))


def count(db, table, m):  # noqa: F811
    return db.execute(f"select count(*) from {table} where merchant_id = %s", (m,)).fetchone()[0]


TODAY = date(2026, 11, 27)


def test_loads_every_row_as_its_own_record(db, data_dir, merchant):  # noqa: F811
    load_uci(db, data_dir, merchant, today=TODAY)
    assert count(db, "products", merchant) == 3
    assert count(db, "customers", merchant) == 2
    assert count(db, "orders", merchant) == 3        # one per invoice
    assert count(db, "order_lines", merchant) == 4
    assert count(db, "inventory_levels", merchant) == 0  # UCI has no stock levels: none are made up


def test_running_it_twice_adds_nothing(db, data_dir, merchant):  # noqa: F811
    load_uci(db, data_dir, merchant, today=TODAY)
    load_uci(db, data_dir, merchant, today=TODAY)
    assert (count(db, "orders", merchant), count(db, "order_lines", merchant), count(db, "products", merchant)) == (3, 4, 3)


def test_dates_move_so_the_last_day_is_yesterday_and_gaps_stay(db, data_dir, merchant):  # noqa: F811
    load_uci(db, data_dir, merchant, today=TODAY)
    days = [r[0] for r in db.execute(
        "select (ordered_at at time zone 'utc')::date from orders where merchant_id = %s order by ordered_at", (merchant,)).fetchall()]
    assert days[-1] == TODAY - timedelta(days=1)
    assert [(b - a).days for a, b in zip(days, days[1:])] == [19, 19]  # 2011-11-01 → 11-20 → 12-09


def test_it_is_labelled_as_uci_data_and_never_as_a_shopify_shop(db, data_dir, merchant):  # noqa: F811
    load_uci(db, data_dir, merchant, today=TODAY)
    name = db.execute("select name from merchants where id = %s", (merchant,)).fetchone()[0]
    assert "UCI" in name and "real" in name.lower()
    sources = {r[0] for t in ("products", "orders", "order_lines", "customers", "locations")
               for r in db.execute(f"select distinct source from {t} where merchant_id = %s", (merchant,)).fetchall()}
    assert sources == {"uci"}


def test_orders_keep_customer_and_amounts_and_lines_without_customer_stay_anonymous(db, data_dir, merchant):  # noqa: F811
    load_uci(db, data_dir, merchant, today=TODAY)
    total, country, has_customer = db.execute(
        "select total, ship_country, customer_id is not null from orders where merchant_id = %s and external_id = '500001'", (merchant,)).fetchone()
    assert float(total) == 24 * 1.25 + 2 * 12.75 and country == "United Kingdom" and has_customer
    assert db.execute("select customer_id from orders where merchant_id = %s and external_id = '500002'", (merchant,)).fetchone()[0] is None
    title = db.execute("select title from products where merchant_id = %s and external_id = '22423'", (merchant,)).fetchone()[0]
    assert title == "Regency Cakestand 3 Tier"
