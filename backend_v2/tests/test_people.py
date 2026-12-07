"""People page numbers (app/people.py) on a tiny made-up shop: exact counts, and Kumo parts only when Kumo results exist."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app import people


def _shop(order_counts: list[int], with_discounts: bool = False):
    now = datetime.now(timezone.utc)
    custs, orders = [], []
    for k, n in enumerate(order_counts):
        cid = uuid4()
        custs.append({"id": cid, "country": "United Kingdom" if k % 2 else "Germany"})
        for j in range(n):
            orders.append({"id": uuid4(), "customer_id": cid, "ordered_at": now - timedelta(days=300 - j * 20 - k), "total": 50.0,
                           "disc": 5.0 if with_discounts and j == n - 1 else 0.0, "has_disc": with_discounts,
                           "ship_lat": 51.5, "ship_lng": -0.1, "ship_city": "London", "ship_province": "England"})
    return custs, orders


def _base(order_counts, sample=False, with_discounts=False):
    custs, orders = _shop(order_counts, with_discounts)
    return people._index(custs, orders, [], [], [], [], sample)


def test_repeat_funnel_counts_are_exact():
    base = _base([1] * 6 + [2] * 5 + [3] * 4 + [5] * 3)
    steps = people.funnel(base, "repeat", "all")
    assert [s["reached"] for s in steps[:4]] == [18, 12, 7, 3]
    assert [s["stuck"] for s in steps[:4]] == [6, 5, 4, 3]
    assert sum(s["stuck"] for s in steps) == 18  # every customer stops at exactly one step


def test_kumo_parts_are_empty_until_kumo_runs():
    base = _base([2] * 10)
    ids = list(base.cust)
    s = people.summary(base, ids)
    assert s["likely_by_day"] is None and s["bands"] is None and s["quiet_regulars"] is None
    for tab in people.TABS["steps"]:
        for sec in people.sections(base, ids, "steps", tab):
            if sec["source"].startswith("kumo") or sec["key"] in people.NEEDS:
                assert sec["state"] in ("not_run", "no_data") and sec["data"] is None, sec["key"]
    assert not any(d["likely"] for d in people.dots(base, ids, 14))


def test_sample_kumo_counts_grow_with_the_days_and_stay_within_14():
    base = _base([3] * 20 + [8] * 20, sample=True)
    s = people.summary(base, list(base.cust))
    by_day = s["likely_by_day"]
    assert len(by_day) == people.HORIZON == 14
    assert all(a <= b for a, b in zip(by_day, by_day[1:]))
    assert by_day[-1] == s["bands"]["high"]


def test_discount_sections_say_no_data_when_orders_carry_none():
    base = _base([2] * 10, sample=True)
    secs = {s["key"]: s for s in people.sections(base, list(base.cust), "steps", "return")}
    assert secs["disc"]["state"] == "no_data"
    base = _base([2] * 10, sample=True, with_discounts=True)
    secs = {s["key"]: s for s in people.sections(base, list(base.cust), "steps", "customers")}
    assert secs["discl"]["state"] == "ready" and secs["discl"]["data"]["used"] == 10


def test_small_countries_are_not_listed():
    base = _base([1] * 4 + [1] * 0)  # 2 in Germany, 2 in the UK: both under the small-number rule
    assert people.country_groups(base, "all") == []
