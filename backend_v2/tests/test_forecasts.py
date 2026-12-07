"""Kumo demand forecasts through the API: ranges, too few sales, stale, and merchant separation."""
import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from test_api import FakeSource, auth, client, db, do_import, shops  # noqa: F401  (fixtures)
from app.main import get_kumo


class FakeKumo:
    """Stands in for NVIDIA's hosted Kumo. Answers every prediction id with a fixed range."""

    def __init__(self, fail: bool = False):
        self.fail = fail
        self.payloads: list[dict] = []

    async def predict(self, payload):
        self.payloads.append(payload)
        if self.fail:
            raise RuntimeError("kumo is down")
        rows = payload["predict"]["instance_table"]["rows"]
        return {"predictions": [{"id": str(r[0]), "quantiles": {"0.1": 2.0, "0.5": 5.0, "0.9": 11.0}} for r in rows]}


@pytest.fixture
def kumo(client):  # noqa: F811
    holder = {"now": FakeKumo()}
    client.app.dependency_overrides[get_kumo] = lambda: holder["now"]
    return holder


def add_recent_orders(db, shop, n):  # noqa: F811
    """n recent orders of the shop's imported product, all before today."""
    product = db.execute("select id from products where merchant_id = %s", (shop.merchant,)).fetchone()[0]
    for i in range(n):
        when = datetime.now(timezone.utc) - timedelta(days=2 + i)
        order = uuid.uuid4()
        db.execute("insert into orders (id, merchant_id, source, external_id, ordered_at) values (%s, %s, 'shopify', %s, %s)",
                   (order, shop.merchant, f"recent-{order}", when))
        db.execute("insert into order_lines (merchant_id, source, external_id, order_id, product_id, quantity, price, ordered_at) values (%s, %s, %s, %s, %s, 2, 10, %s)",
                   (shop.merchant, "shopify", f"recent-line-{order}", order, product, when))
    return product


def forecast(client, shop):  # noqa: F811
    # the owner said yes to Kumo (onboarding); without it the run is refused (test_onboarding)
    client.put(f"/merchants/{shop.merchant}/kumo-consent", json={"kumo_consent": True}, headers=auth(shop.user))
    return client.post(f"/merchants/{shop.merchant}/forecasts", headers=auth(shop.user))


def product_view(client, shop):  # noqa: F811
    return client.get(f"/merchants/{shop.merchant}/command", headers=auth(shop.user)).json()["products"][0]


def test_forecast_needs_login(client, shops, kumo):  # noqa: F811
    a, _ = shops
    assert client.post(f"/merchants/{a.merchant}/forecasts").status_code == 401


def test_merchant_a_cannot_forecast_for_merchant_b(client, shops, kumo, db):  # noqa: F811
    a, b = shops
    r = client.post(f"/merchants/{b.merchant}/forecasts", headers=auth(a.user))
    assert r.status_code == 403
    assert kumo["now"].payloads == []
    assert db.execute("select count(*) from kumo_runs where merchant_id = %s", (b.merchant,)).fetchone()[0] == 0


def test_forecast_shows_a_range_on_command(client, shops, kumo, db):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 3)
    assert forecast(client, a).status_code == 202
    p = product_view(client, a)
    assert p["forecast_state"] == "forecast"
    assert {k: p["forecast"][k] for k in ("lower", "value", "upper")} == {"lower": 2.0, "value": 5.0, "upper": 11.0}
    made = datetime.fromisoformat(p["forecast"]["generated_at"])
    assert abs(datetime.now(timezone.utc) - made) < timedelta(minutes=5)
    run = db.execute("select status, model, query_name from kumo_runs where merchant_id = %s", (a.merchant,)).fetchone()
    assert run == ("done", "relational", "demand_14d")


def test_too_few_sales_is_not_sent_and_shows_no_number(client, shops, kumo, db):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 2)
    forecast(client, a)
    p = product_view(client, a)
    assert p["forecast_state"] == "too_few_sales"
    assert p["forecast"] is None
    assert kumo["now"].payloads == []  # nothing worth asking Kumo


def test_kumo_down_makes_forecasts_stale(client, shops, kumo, db):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 3)
    forecast(client, a)
    kumo["now"] = FakeKumo(fail=True)
    forecast(client, a)
    p = product_view(client, a)
    assert p["forecast_state"] == "stale"
    assert {k: p["forecast"][k] for k in ("lower", "value", "upper")} == {"lower": 2.0, "value": 5.0, "upper": 11.0}
    first_run = db.execute("select generated_at from predictions where merchant_id = %s", (a.merchant,)).fetchone()[0]
    assert datetime.fromisoformat(p["forecast"]["generated_at"]) == first_run  # the stale range says when it is from
    statuses = [r[0] for r in db.execute("select status from kumo_runs where merchant_id = %s order by created_at", (a.merchant,)).fetchall()]
    assert statuses == ["done", "failed"]
    error = db.execute("select error from kumo_runs where merchant_id = %s and status = 'failed'", (a.merchant,)).fetchone()[0]
    assert error == "RuntimeError"


def test_kumo_payload_has_no_personal_data_or_titles(client, shops, kumo, db):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    product = add_recent_orders(db, a, 3)
    forecast(client, a)
    text = json.dumps(kumo["now"].payloads)
    for value in ["Jane", "Doe", "jane@example.test", "1 Secret Street", "Utrecht", "a shirt"]:
        assert value not in text, value
    assert str(product) in text


def test_forecasts_show_only_for_own_merchant(client, shops, kumo, db):  # noqa: F811
    a, b = shops
    do_import(client, a, "a")
    do_import(client, b, "b")
    add_recent_orders(db, a, 3)
    forecast(client, a)
    assert product_view(client, a)["forecast_state"] == "forecast"
    assert product_view(client, b)["forecast_state"] == "not_run"  # b never had a Kumo run
    assert db.execute("select count(*) from predictions where merchant_id = %s", (b.merchant,)).fetchone()[0] == 0


def test_service_reads_only_own_forecast_runs(client, shops, kumo, db):  # noqa: F811
    """Product ids differ per merchant, so a leak would not show on Command. Check the read itself."""
    a, b = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 3)
    forecast(client, a)
    svc = client.app.state.service
    ranges, _ = client.portal.call(svc.latest_demand_forecasts, a.merchant)
    assert len(ranges) == 1
    assert client.portal.call(svc.latest_demand_forecasts, b.merchant) == ({}, False)


def test_forecast_without_kumo_key_is_refused(client, shops):  # noqa: F811
    a, _ = shops
    assert forecast(client, a).status_code == 503



# Call budget and cost log (PB0001 01/02): a run never makes more Kumo calls than its budget,
# best sellers go first, and every run records how many calls and bytes it used.

def add_product_with_orders(db, shop, title, n):  # noqa: F811
    product = uuid.uuid4()
    db.execute("insert into products (id, merchant_id, source, external_id, title) values (%s, %s, 'shopify', %s, %s)",
               (product, shop.merchant, f"p-{product}", title))
    for i in range(n):
        when = datetime.now(timezone.utc) - timedelta(days=2 + i)
        order = uuid.uuid4()
        db.execute("insert into orders (id, merchant_id, source, external_id, ordered_at) values (%s, %s, 'shopify', %s, %s)",
                   (order, shop.merchant, f"o-{order}", when))
        db.execute("insert into order_lines (merchant_id, source, external_id, order_id, product_id, quantity, price, ordered_at) values (%s, 'shopify', %s, %s, %s, 1, 10, %s)",
                   (shop.merchant, f"l-{order}", order, product, when))
    return product


@pytest.fixture
def budget(client, monkeypatch):  # noqa: F811
    from app import forecast as fc
    from app.config import Settings, get_settings
    monkeypatch.setattr(fc, "BATCH", 1)  # one product per call, so the budget is easy to see
    holder = {"calls": 1}
    client.app.dependency_overrides[get_settings] = lambda: Settings(nvidia_api_key="x", kumo_max_calls_per_run=holder["calls"])
    return holder


def test_run_stops_at_the_call_budget_and_forecasts_best_sellers_first(client, shops, kumo, budget, db):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    slow = add_product_with_orders(db, a, "slow", 3)
    fast = add_product_with_orders(db, a, "fast", 9)
    forecast(client, a)
    assert len(kumo["now"].payloads) == 1
    predicted = {r[0] for r in db.execute("select entity_id from predictions where merchant_id = %s", (a.merchant,)).fetchall()}
    assert predicted == {fast} and slow not in predicted


def test_run_records_calls_and_payload_size(client, shops, kumo, budget, db):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    add_product_with_orders(db, a, "one", 3)
    add_product_with_orders(db, a, "two", 4)
    budget["calls"] = 5
    forecast(client, a)
    calls, size, status = db.execute("select calls, payload_bytes, status from kumo_runs where merchant_id = %s", (a.merchant,)).fetchone()
    assert status == "done" and calls == len(kumo["now"].payloads) == 2
    assert size == sum(len(json.dumps(p, separators=(",", ":"), ensure_ascii=False).encode()) for p in kumo["now"].payloads)



# Stale by age (PB0001 03/02): a forecast older than 48 hours is shown as stale, even if no run failed.

def age_last_run(db, shop, hours):  # noqa: F811
    when = datetime.now(timezone.utc) - timedelta(hours=hours)
    db.execute("update kumo_runs set created_at = %s where merchant_id = %s", (when, shop.merchant))
    db.execute("update predictions set generated_at = %s where merchant_id = %s", (when, shop.merchant))


@pytest.mark.parametrize("hours, state", [(47, "forecast"), (49, "stale")])
def test_forecast_goes_stale_after_48_hours(client, shops, kumo, db, hours, state):  # noqa: F811
    a, _ = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 3)
    forecast(client, a)
    age_last_run(db, a, hours)
    assert product_view(client, a)["forecast_state"] == state



# Review fixes (PB0001 02/07, review 02/05 R1-R6)

def command_state(client, shop, product):  # noqa: F811
    rows = client.get(f"/merchants/{shop.merchant}/command", headers=auth(shop.user)).json()["products"]
    return next(p for p in rows if p["id"] == str(product))


def test_products_past_the_budget_keep_their_last_range_marked_stale(client, shops, kumo, budget, db):  # noqa: F811
    """R1: a product the call budget leaves out keeps its last range, shown as stale, not "too few sales"."""
    a, _ = shops
    do_import(client, a, "a")
    slow = add_product_with_orders(db, a, "slow", 3)
    fast = add_product_with_orders(db, a, "fast", 9)
    budget["calls"] = 2
    forecast(client, a)
    budget["calls"] = 1
    forecast(client, a)
    assert command_state(client, a, fast)["forecast_state"] == "forecast"
    cut = command_state(client, a, slow)
    assert cut["forecast_state"] == "stale" and cut["forecast"]["value"] == 5.0


class SlowKumo:
    def __init__(self, seconds):
        self.seconds = seconds

    async def predict(self, payload):
        import asyncio
        await asyncio.sleep(self.seconds)
        return {"predictions": []}


class CancelledKumo:
    async def predict(self, payload):
        import asyncio
        raise asyncio.CancelledError


def run_directly(client, shop, kumo, **kw):  # noqa: F811
    from app.forecast import run_demand_forecast
    svc = client.app.state.service
    return client.portal.call(lambda: run_demand_forecast(svc, kumo, shop.merchant, **kw))


def last_run(db, shop):  # noqa: F811
    return db.execute("select status, error from kumo_runs where merchant_id = %s order by created_at desc limit 1", (shop.merchant,)).fetchone()


def test_a_cancelled_run_is_marked_failed_not_left_running(client, shops, db):  # noqa: F811
    """R2: a worker shutdown mid-run must not leave the run 'running' forever."""
    import asyncio
    import concurrent.futures
    a, _ = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 3)
    # the cancel is re-raised; through the test portal it arrives as concurrent.futures.CancelledError
    with pytest.raises((asyncio.CancelledError, concurrent.futures.CancelledError)):
        run_directly(client, a, CancelledKumo())
    assert last_run(db, a)[0] == "failed"


def test_a_run_that_cannot_save_is_marked_failed(client, shops, kumo, db, monkeypatch):  # noqa: F811
    """R2: a database error while saving must fail the run (so old forecasts go stale), not leave it running."""
    a, _ = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 3)
    svc = client.app.state.service

    async def broken(*args, **kw):
        raise RuntimeError("disk full")
    monkeypatch.setattr(svc, "save_predictions", broken)
    run_directly(client, a, kumo["now"])
    assert last_run(db, a) == ("failed", "RuntimeError")


def test_a_run_stops_at_its_deadline(client, shops, db):  # noqa: F811
    """R3: one run has an overall time limit; past it the run fails and forecasts go stale."""
    import time
    a, _ = shops
    do_import(client, a, "a")
    add_recent_orders(db, a, 3)
    t = time.monotonic()
    run_directly(client, a, SlowKumo(30), deadline_s=0.3)
    assert time.monotonic() - t < 5
    assert last_run(db, a) == ("failed", "TimeoutError")


class RetryingKumo(FakeKumo):
    """Like KumoClient: reports how many HTTP requests (tries) it really made."""
    def __init__(self):
        super().__init__()
        self.attempts_made = 0

    async def predict(self, payload):
        self.attempts_made += 3  # two busy answers, then success
        return await super().predict(payload)


def test_cost_log_counts_every_http_try_and_the_bytes_really_sent(client, shops, budget, db):  # noqa: F811
    """R5: calls = HTTP requests incl. retries; bytes = the compact UTF-8 JSON that goes over the wire."""
    a, _ = shops
    do_import(client, a, "a")
    add_product_with_orders(db, a, "one", 3)
    k = RetryingKumo()
    client.app.dependency_overrides[get_kumo] = lambda: k
    forecast(client, a)
    calls, size = db.execute("select calls, payload_bytes from kumo_runs where merchant_id = %s", (a.merchant,)).fetchone()
    assert calls == 3
    assert size == sum(len(json.dumps(p, separators=(",", ":"), ensure_ascii=False).encode()) for p in k.payloads)


@pytest.mark.parametrize("bad", [0, -1, 10_000])
def test_call_budget_setting_must_be_sensible(bad):
    """R6: 0 or a negative budget would silently hide every forecast."""
    from pydantic import ValidationError
    from app.config import Settings
    with pytest.raises(ValidationError):
        Settings(database_url="x", supabase_jwt_secret="x", kumo_max_calls_per_run=bad)


def test_track_record_does_not_count_a_carried_range_twice(client, shops, kumo, budget, db):  # noqa: F811
    """R1 side effect: the copy of a range carried into a later run is not a second prediction in the track record."""
    a, _ = shops
    do_import(client, a, "a")
    slow = add_product_with_orders(db, a, "slow", 3)
    add_product_with_orders(db, a, "fast", 9)
    budget["calls"] = 2
    forecast(client, a)
    budget["calls"] = 1
    forecast(client, a)
    over = datetime.now(timezone.utc) - timedelta(days=20)  # both 14-day windows are over
    db.execute("update predictions set generated_at = %s where merchant_id = %s", (over, a.merchant))
    detail = client.get(f"/merchants/{a.merchant}/products/{slow}", headers=auth(a.user)).json()
    assert len(detail["track_record"]) == 1
