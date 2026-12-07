"""People page: Repeat funnel and globe (docs/people-panels.md).

Shopify parts are exact counts from this shop's orders. Kumo parts (chance to order in the next 14 days, next order day,
discount use, return risk, next step, next products) are not run yet: they come back as `kumo_state = "not_run"` with
no numbers. Local development may set PEOPLE_SAMPLE_KUMO=1 to fill them with a clearly marked sample (never in production).
Per-customer values are never added up into totals; Kumo looks 14 days ahead at most. Customer ids only, no names.
"""
from __future__ import annotations

import asyncio
import random
import time
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from statistics import median
from typing import Any
from uuid import UUID

MIN_COUNT = 5
HORIZON = 14
WINDOWS = {"all": None, "12m": 365, "6m": 183}
TABS = {
    "steps": {"overview": ["bands", "wait", "typ"], "return": ["when", "fc", "disc", "move", "odd"],
              "products": ["bought", "what", "pairs", "items", "ret"], "customers": ["top", "spend", "discl", "ctry"], "why": ["why", "check"]},
    "countries": {"overview": ["where", "region", "bands", "typ"], "return": ["first", "when", "fc", "cmp", "far", "wk", "months", "disc", "move", "odd"],
                  "products": ["bought", "what", "pairs", "items", "ret"], "customers": ["top", "spend", "discl", "base"], "why": ["why", "check"]},
}
# where each section's numbers come from (the chip in the panel)
SOURCE = {
    "bands": "kumo_relational", "wait": "shopify", "typ": "shopify", "ctry": "shopify", "bought": "shopify", "top": "shopify_kumo",
    "when": "kumo_relational", "fc": "kumo_forecast", "disc": "kumo_relational", "move": "our_math", "odd": "kumo_anomaly",
    "what": "kumo_relational", "pairs": "our_math", "items": "kumo_relational", "ret": "kumo_relational", "spend": "kumo_relational",
    "discl": "shopify", "why": "kumo_explain", "check": "our_math", "where": "kumo_relational", "region": "kumo_relational",
    "first": "kumo_relational", "cmp": "shopify", "far": "shopify", "wk": "shopify", "months": "shopify", "base": "shopify",
}
# what a section still needs before it can show real numbers (besides a Kumo run)
NEEDS = {"fc": "gpu", "odd": "gpu", "why": "explain_check", "ret": "refund_sync", "move": "saved_runs", "check": "saved_runs"}

THEMES = {
    "repeat": {"name": "Repeat orders", "q": "Do customers keep ordering?", "metric": "n", "th": [1, 2, 3, 5, 10, 20], "hero": "came back for a 2nd order"},
    "spend": {"name": "Spend", "q": "How much do customers grow into?", "metric": "spent", "th": [0.01, 250, 500, 1000, 2500, 5000], "hero": "spent £250 or more"},
    "range": {"name": "Product range", "q": "Do customers try more of your range?", "metric": "range", "th": [1, 5, 10, 25, 50, 100], "hero": "bought 5 or more different products"},
    "first90": {"name": "First 90 days", "q": "How fast do new customers come back?", "hero": "made a 2nd order within 30 days"},
}

# UCI and Shopify country names -> (name on the globe, ISO code)
COUNTRY = {
    "United Kingdom": ("United Kingdom", "GB"), "Germany": ("Germany", "DE"), "France": ("France", "FR"), "EIRE": ("Ireland", "IE"), "Ireland": ("Ireland", "IE"),
    "Spain": ("Spain", "ES"), "Netherlands": ("Netherlands", "NL"), "Belgium": ("Belgium", "BE"), "Switzerland": ("Switzerland", "CH"), "Portugal": ("Portugal", "PT"),
    "Australia": ("Australia", "AU"), "Norway": ("Norway", "NO"), "Italy": ("Italy", "IT"), "Channel Islands": ("Channel Islands", "JE"), "Finland": ("Finland", "FI"),
    "Cyprus": ("Cyprus", "CY"), "Sweden": ("Sweden", "SE"), "Austria": ("Austria", "AT"), "Denmark": ("Denmark", "DK"), "Japan": ("Japan", "JP"), "Poland": ("Poland", "PL"),
    "USA": ("United States of America", "US"), "United States": ("United States of America", "US"), "Israel": ("Israel", "IL"), "Singapore": ("Singapore", "SG"),
    "Iceland": ("Iceland", "IS"), "Canada": ("Canada", "CA"), "Greece": ("Greece", "GR"), "Malta": ("Malta", "MT"), "United Arab Emirates": ("United Arab Emirates", "AE"),
    "RSA": ("South Africa", "ZA"), "South Africa": ("South Africa", "ZA"), "Lebanon": ("Lebanon", "LB"), "Lithuania": ("Lithuania", "LT"), "Brazil": ("Brazil", "BR"),
    "Czech Republic": ("Czechia", "CZ"), "Bahrain": ("Bahrain", "BH"), "Saudi Arabia": ("Saudi Arabia", "SA"), "Hong Kong": ("Hong Kong", "HK"), "Thailand": ("Thailand", "TH"),
    "Korea": ("South Korea", "KR"), "Nigeria": ("Nigeria", "NG"), "Bermuda": ("Bermuda", "BM"),
}


def _band_cut(n: int, since: int, gap: float, rnd: random.Random) -> str:
    s = min(n, 20) / 20 * 0.4 + max(0.0, 1 - since / (gap * 1.8)) * 0.5 + (rnd.random() - 0.5) * 0.3
    return "high" if s > 0.55 else "medium" if s > 0.32 else "low"


@dataclass
class Cust:
    id: UUID
    code: str
    country: str | None
    orders: list[tuple[date, float, UUID, bool, int]] = field(default_factory=list)  # day, total, order id, discount used, hour
    lat: float | None = None
    lng: float | None = None
    city: str | None = None
    province: str | None = None
    # derived
    n: int = 0
    first: date = date.min
    since: int = 0
    spent: float = 0.0
    gap: float = 60.0
    items_med: float = 0.0
    products: Counter = field(default_factory=Counter)
    first_buys: list[date] = field(default_factory=list)  # the day each distinct product was first bought, sorted
    # SAMPLE Kumo (only when PEOPLE_SAMPLE_KUMO=1)
    band: str | None = None
    pday: int | None = None
    kdisc: bool = False
    ret: bool = False
    up: bool = False
    down: bool = False


@dataclass
class Base:
    today: date
    sample: bool
    cust: dict[UUID, Cust]
    titles: dict[UUID, str]
    items: dict[UUID, int]
    order_products: dict[UUID, list[UUID]]
    loaded_at: float
    has_discounts: bool = True
    groups: dict = field(default_factory=dict)


_CACHE: dict[tuple[UUID, bool], Base] = {}
_LOCKS: dict[UUID, asyncio.Lock] = defaultdict(asyncio.Lock)
_REFRESHING: set[tuple[UUID, bool]] = set()
TTL = 600.0  # after this the cached numbers are refreshed in the background; requests keep getting the cached ones meanwhile


async def load(svc, merchant_id: UUID, sample: bool) -> Base:
    """All of the shop's customers and orders, indexed once and cached. Only the very first request waits (about 1-2 s);
    after TTL the cache refreshes in the background while requests keep the previous numbers."""
    key = (merchant_id, sample)
    hit = _CACHE.get(key)
    if hit:
        if time.monotonic() - hit.loaded_at > TTL and key not in _REFRESHING:
            _REFRESHING.add(key)

            async def refresh() -> None:
                try:
                    _CACHE[key] = await _build(svc, merchant_id, sample)
                finally:
                    _REFRESHING.discard(key)
            asyncio.get_running_loop().create_task(refresh())
        return hit
    async with _LOCKS[merchant_id]:
        hit = _CACHE.get(key)
        if hit:
            return hit
        _CACHE[key] = await _build(svc, merchant_id, sample)
        return _CACHE[key]


async def warm(svc, sample: bool) -> None:
    """Server start: build the cache for every shop with customers, so the first visit to the page does not wait."""
    for r in await svc._all("select distinct merchant_id from customers", ()):
        try:
            await load(svc, r["merchant_id"], sample)
        except Exception:  # noqa: BLE001 - warming is best effort; the page loads it on demand anyway
            pass


async def _build(svc, merchant_id: UUID, sample: bool) -> Base:
    """The six queries run side by side on separate connections, then one indexing pass."""
    q = (merchant_id,)
    custs, orders, items, cprod, recent, titles = await asyncio.gather(
        svc._all("select id, country from customers where merchant_id = %s", q),
        svc._all(
            """select id, customer_id, ordered_at, coalesce(total, 0)::float as total, coalesce(discounts, 0)::float as disc, discounts is not null as has_disc,
                      ship_lat, ship_lng, ship_city, ship_province
               from orders where merchant_id = %s and cancelled_at is null and customer_id is not null order by ordered_at""", q),
        svc._all("select order_id, sum(quantity)::int as q from order_lines where merchant_id = %s group by order_id", q),
        svc._all(
            """select o.customer_id, l.product_id, sum(l.quantity)::int as q, min(l.ordered_at) as first_at from order_lines l join orders o on o.merchant_id = l.merchant_id and o.id = l.order_id
               where l.merchant_id = %s and o.customer_id is not null and l.product_id is not null group by 1, 2""", q),
        svc._all(
            """with top as (select product_id from order_lines where merchant_id = %(m)s and ordered_at >= now() - interval '365 days' and product_id is not null
                            group by product_id order by sum(quantity) desc limit 150)
               select order_id, product_id from order_lines where merchant_id = %(m)s and ordered_at >= now() - interval '365 days' and product_id in (select product_id from top)""",
            {"m": merchant_id}),
        svc._all("select id, title from products where merchant_id = %s", q))
    return await asyncio.to_thread(_index, custs, orders, items, cprod, recent, titles, sample)


def _index(custs, orders, items, cprod, recent, titles, sample: bool) -> Base:
    today = datetime.now(timezone.utc).date()
    cust: dict[UUID, Cust] = {r["id"]: Cust(id=r["id"], code=str(r["id"]).replace("-", "")[:6].upper(), country=r["country"]) for r in custs}
    for o in orders:
        c = cust.get(o["customer_id"])
        if c is None:
            continue
        ts = o["ordered_at"].astimezone(timezone.utc)
        c.orders.append((ts.date(), o["total"], o["id"], o["disc"] > 0, ts.hour))
        if o["ship_lat"] is not None:
            c.lat, c.lng = o["ship_lat"], o["ship_lng"]
        if o["ship_city"]:
            c.city, c.province = o["ship_city"], o["ship_province"]
    item_q = {r["order_id"]: r["q"] for r in items}
    for r in cprod:
        c = cust.get(r["customer_id"])
        if c is not None:
            c.products[r["product_id"]] += r["q"]
            c.first_buys.append(r["first_at"].astimezone(timezone.utc).date())
    op: dict[UUID, list[UUID]] = defaultdict(list)
    for r in recent:
        op[r["order_id"]].append(r["product_id"])
    for c in list(cust.values()):
        if not c.orders:
            del cust[c.id]
            continue
        c.first_buys.sort()
        c.n = len(c.orders)
        c.first, last = c.orders[0][0], c.orders[-1][0]
        c.since = (today - last).days
        c.spent = sum(x[1] for x in c.orders)
        c.gap = max(3.0, (last - c.first).days / (c.n - 1)) if c.n > 1 else 60.0
        c.items_med = median(item_q.get(x[2], 0) for x in c.orders)
        if sample:
            rnd = random.Random(zlib.crc32(c.code.encode()))
            c.band = _band_cut(c.n, c.since, c.gap, rnd)
            if c.band == "high":
                d = round(c.gap - c.since + (rnd.random() - 0.5) * c.gap * 0.4)
                c.pday = d if 1 <= d <= HORIZON else 1 + int(rnd.random() ** 0.9 * HORIZON)
                c.pday = min(HORIZON, c.pday)
            c.kdisc = c.band == "high" and rnd.random() < (0.45 if c.orders[-1][3] else 0.12)
            c.ret = c.n >= 2 and rnd.random() < 0.07
            c.up = c.band == "high" and rnd.random() < 0.12
            c.down = c.band != "high" and rnd.random() < 0.05
    return Base(today=today, sample=sample, cust=cust, titles={r["id"]: r["title"] for r in titles}, items=item_q,
                order_products=dict(op), loaded_at=time.monotonic(), has_discounts=any(o["has_disc"] for o in orders))


# ---------------------------------------------------------------- groups

def _in_window(base: Base, c: Cust, win: str) -> bool:
    days = WINDOWS[win]
    return days is None or (base.today - c.first).days <= days


def _reach_dates(c: Cust, metric: str) -> list[tuple[float, date]]:
    """(running total, day) per step of the customer's history: orders so far, money spent so far, or distinct products so far."""
    if metric == "range":
        return [(i + 1, d) for i, d in enumerate(c.first_buys)]
    out, acc = [], 0.0
    for i, (d, t, _, _, _) in enumerate(c.orders):
        acc = i + 1 if metric == "n" else acc + t
        out.append((acc, d))
    return out


def _when(rd, threshold):
    for acc, d in rd:
        if acc >= threshold:
            return d
    return None


def funnel(base: Base, theme: str, win: str) -> list[dict]:
    key = ("funnel", theme, win)
    if key in base.groups:
        return base.groups[key]
    ids = [c for c in base.cust.values() if _in_window(base, c, win)]
    steps: list[dict] = []
    T = THEMES[theme]
    if theme in ("repeat", "spend", "range"):
        rd = {c.id: _reach_dates(c, T["metric"]) for c in ids}
        th = T["th"]
        for i, v in enumerate(th):
            reached = [c for c in ids if _when(rd[c.id], v)]
            nxt = th[i + 1] if i + 1 < len(th) else None
            went = [c for c in reached if nxt and _when(rd[c.id], nxt)]
            wset = {c.id for c in went}
            gaps = sorted((_when(rd[c.id], nxt) - _when(rd[c.id], v)).days for c in went)
            steps.append({"label": _label(theme, v), "reached": len(reached), "went": len(went),
                          "days": gaps[len(gaps) // 2] if gaps else None,
                          "days_range": [gaps[len(gaps) // 10], gaps[(len(gaps) * 9) // 10]] if len(gaps) >= MIN_COUNT else None,
                          "ids": [c.id for c in reached if c.id not in wset]})
    else:  # first90: customers who started at least 90 days ago
        ids = [c for c in ids if (base.today - c.first).days >= 90]
        defs = [("First order", 1, 0), ("2nd order within 30 days", 2, 30), ("3rd order within 60 days", 3, 60), ("5 orders within 90 days", 5, 90)]
        sets = [[c for c in ids if c.n >= k and (k == 1 or (c.orders[k - 1][0] - c.first).days <= dd)] for _, k, dd in defs]
        for i, (lbl, _, _) in enumerate(defs):
            nxt = {c.id for c in sets[i + 1]} if i + 1 < len(sets) else set()
            steps.append({"label": lbl, "reached": len(sets[i]), "went": len(nxt), "days": None, "days_range": None,
                          "ids": [c.id for c in sets[i] if c.id not in nxt]})
    for s in steps:
        s["stuck"] = len(s["ids"])
    base.groups[key] = steps
    return steps


def _label(theme: str, v: float) -> str:
    if theme == "repeat":
        return f"{v:g} order" + ("s" if v > 1 else "")
    if theme == "spend":
        return "Any order" if v < 1 else f"Spent £{v:,.0f}+"
    return "1 product" if v < 5 else f"{v:g}+ products"


def country_groups(base: Base, win: str) -> list[dict]:
    key = ("countries", win)
    if key in base.groups:
        return base.groups[key]
    by: dict[str, list[UUID]] = defaultdict(list)
    for c in base.cust.values():
        if c.country in COUNTRY and _in_window(base, c, win):
            by[COUNTRY[c.country][1]].append(c.id)
    names = {iso: nm for nm, iso in COUNTRY.values()}
    out = [{"iso": iso, "name": names[iso], "ids": ids} for iso, ids in by.items() if len(ids) >= MIN_COUNT]
    out.sort(key=lambda g: -len(g["ids"]))
    base.groups[key] = out
    return out


# ---------------------------------------------------------------- numbers per group

def _q(v: list[int], q: float) -> int:
    v = sorted(v)
    return v[min(len(v) - 1, max(0, round(q * (len(v) - 1))))] if v else 0


def kumo_counts(base: Base, cs: list[Cust]) -> dict:
    """The Kumo headline numbers for a group, per day 1..14 so the slider needs no new request. None when Kumo has not run."""
    if not base.sample:
        return {"likely_by_day": None, "bands": None, "quiet_regulars": None}
    hi = [c for c in cs if c.band == "high"]
    return {"likely_by_day": [sum(1 for c in hi if (c.pday or 99) <= h) for h in range(1, HORIZON + 1)],
            "bands": {"high": len(hi), "medium": sum(c.band == "medium" for c in cs), "low": sum(c.band == "low" for c in cs)},
            "quiet_regulars": sum(1 for c in cs if c.n >= 2 and 45 < c.since <= 180 and c.band == "low")}


def likely_next_step(base: Base, ids: list[UUID]) -> int | None:
    """K7 (SAMPLE until Kumo runs it): customers at this step with a high chance to reach the next step within 14 days."""
    if not base.sample:
        return None
    return sum(1 for i in ids if base.cust[i].band == "high" and zlib.crc32(base.cust[i].code.encode()) % 100 < 45)


def summary(base: Base, ids: list[UUID]) -> dict:
    cs = [base.cust[i] for i in ids]
    return {"customers": len(cs), "came_back": sum(1 for c in cs if c.n >= 2), "one_order": sum(1 for c in cs if c.n == 1),
            "regulars": sum(1 for c in cs if c.n >= 2 and 45 < c.since <= 180), **kumo_counts(base, cs)}


def sections(base: Base, ids: list[UUID], kind: str, tab: str, extra: dict | None = None) -> list[dict]:
    cs = [base.cust[i] for i in ids]
    hi = [c for c in cs if c.band == "high"]
    kumo = base.sample
    out = []
    for key in TABS[kind][tab]:
        src = SOURCE[key]
        is_kumo = src.startswith("kumo") or src == "shopify_kumo"
        data = _section(base, key, cs, hi, extra or {})
        state = "ready"
        if is_kumo and not kumo and key not in ("top",):
            state, data = "not_run", None
        elif key in NEEDS and not kumo:
            state, data = "not_run", None
        if key in ("disc", "discl") and not base.has_discounts:
            state, data = "no_data", None  # this shop's orders carry no discount information (UCI has none)
        if data is None and state == "ready":
            state = "empty"
        on_kumo = is_kumo or key in NEEDS  # move/check are our math on saved Kumo runs, so they are sample too
        out.append({"key": key, "source": src, "state": state, "needs": NEEDS.get(key), "sample": bool(on_kumo and kumo), "data": data})
    return out


def _section(base: Base, key: str, cs: list[Cust], hi: list[Cust], extra: dict) -> Any:
    today, n = base.today, len(cs)
    if key == "bands":
        return kumo_counts(base, cs)["bands"]
    if key == "wait":
        w = [0, 0, 0]
        for c in cs:
            w[0 if c.since <= 14 else 1 if c.since <= 60 else 2] += 1
        return {"d0_14": w[0], "d15_60": w[1], "d60_plus": w[2]}
    if key == "typ":
        return {"orders": round(median(c.n for c in cs)), "spent": round(median(c.spent for c in cs)), "days_since": round(median(c.since for c in cs)), "customers": n} if cs else None
    if key == "ctry":
        cnt = Counter(COUNTRY.get(c.country or "", (c.country or "Unknown", ""))[0] for c in cs)
        return [{"name": k, "customers": v} for k, v in cnt.most_common(4) if v >= MIN_COUNT]
    if key == "bought":
        p = Counter()
        for c in cs:
            p.update(c.products)
        return [{"title": base.titles.get(k, "–"), "units": v} for k, v in p.most_common(5)]
    if key == "top":
        top = sorted(cs, key=lambda c: -c.spent)[:8]
        fav = lambda c: base.titles.get(c.products.most_common(1)[0][0], "–") if c.products else "–"  # noqa: E731
        return [{"code": c.code, "country": COUNTRY.get(c.country or "", (c.country or "Unknown", ""))[0], "orders": c.n, "spent": round(c.spent), "days_since": c.since,
                 "band": c.band, "next_day": c.pday, "next_product": fav(c) if base.sample else None} for c in top]
    if key == "when":
        return {"by_day": [sum(1 for c in hi if c.pday == h) for h in range(1, HORIZON + 1)]}
    if key == "fc":
        daily = Counter(d for c in cs for d, *_ in c.orders if (today - d).days <= 120)
        days = []
        for h in range(1, HORIZON + 1):
            d = today + timedelta(days=h)
            prev = [daily.get(d - timedelta(weeks=w), 0) for w in range(1, 9)]
            days.append({"date": str(d), "low": _q(prev, 0.1), "mid": _q(prev, 0.5), "high": _q(prev, 0.9)})
        return {"days": days}
    if key == "odd":
        daily = Counter(d for c in cs for d, *_ in c.orders if (today - d).days <= 120)
        best = None
        for back in range(1, 61):
            d = today - timedelta(days=back)
            prev = [daily.get(d - timedelta(weeks=w), 0) for w in range(1, 9)]
            lo, hi_ = min(prev), max(prev)
            v = daily.get(d, 0)
            gap = (lo - v) if v < lo else (v - hi_) if v > hi_ else 0
            if hi_ >= 3 and gap > 0 and (best is None or gap / max(1, hi_) > best[0]):
                best = (gap / max(1, hi_), {"date": str(d), "orders": v, "usual_low": lo, "usual_high": hi_})
        return best[1] if best else {"date": None}
    if key == "disc":
        return {"likely_code": sum(c.kdisc for c in cs), "used_code_last": sum(c.orders[-1][3] for c in cs)}
    if key == "discl":
        used = sum(c.orders[-1][3] for c in cs)
        return {"used": used, "not_used": n - used}
    if key == "move":
        return {"up": sum(c.up for c in cs), "down": sum(c.down for c in cs)}
    if key == "what":
        p = Counter()
        for c in hi:
            if c.products:
                p[base.titles.get(c.products.most_common(1)[0][0], "–")] += 1
        return [{"title": k, "customers": v} for k, v in p.most_common(5)]
    if key == "pairs":
        keep_counter = Counter()
        orders = [x[2] for c in cs for x in c.orders if (today - x[0]).days <= 365]
        for oid in orders:
            keep_counter.update(base.order_products.get(oid, []))
        keep = {p for p, _ in keep_counter.most_common(40)}
        pairs = Counter()
        for oid in orders:
            ps = sorted({p for p in base.order_products.get(oid, []) if p in keep})
            for i in range(len(ps)):
                for j in range(i + 1, len(ps)):
                    pairs[(ps[i], ps[j])] += 1
        return [{"a": base.titles.get(a, "–"), "b": base.titles.get(b, "–"), "orders": v} for (a, b), v in pairs.most_common(4) if v >= MIN_COUNT]
    if key == "items":
        x = [0, 0, 0]
        for c in hi:
            x[0 if c.items_med < 12 else 1 if c.items_med < 60 else 2] += 1
        return {"small": x[0], "medium": x[1], "large": x[2]}
    if key == "spend":
        x = [0, 0, 0]
        for c in hi:
            v = c.spent / c.n * max(1, HORIZON // max(3, round(c.gap)))
            x[0 if v < 150 else 1 if v < 600 else 2] += 1
        return {"under_150": x[0], "mid": x[1], "over_600": x[2]}
    if key == "ret":
        p = Counter(base.titles.get(c.products.most_common(1)[0][0], "–") for c in cs if c.ret and c.products)
        return {"customers": sum(c.ret for c in cs), "top_product": p.most_common(1)[0][0] if p else None}
    if key == "why":
        if not hi:
            return []
        gap = round(median(c.gap for c in hi))
        reasons = [{"reason": f"Orders about every {gap} days", "direction": "up", "weight": "high"},
                   {"reason": f"Last order {round(median(c.since for c in cs))} days ago", "direction": "up" if median(c.since for c in cs) <= gap * 1.3 else "down", "weight": "medium"},
                   {"reason": f"{median(c.n for c in cs):g} orders so far", "direction": "up" if median(c.n for c in cs) >= 3 else "down", "weight": "medium"}]
        return reasons
    if key == "check":
        said = len(hi)
        rnd = random.Random(said * 31 + n)
        return {"said_high": said, "ordered": round(said * (0.55 + rnd.random() * 0.15)), "ordered_not_high": round((n - said) * (0.03 + rnd.random() * 0.03))}
    # ---- country only
    if key in ("where", "region"):
        attr = "city" if key == "where" else "province"
        sel = [c for c in hi if getattr(c, attr) and (c.pday or 99) <= extra.get("days", HORIZON)]
        cnt = Counter(getattr(c, attr) for c in sel)
        pos: dict[str, list[tuple[float, float]]] = defaultdict(list)
        for c in sel:
            if c.lat is not None and c.lng is not None:
                pos[getattr(c, attr)].append((c.lat, c.lng))
        return [{"name": k, "likely": v, "lat": round(median(p[0] for p in pos[k]), 3) if pos[k] else None,
                 "lng": round(median(p[1] for p in pos[k]), 3) if pos[k] else None} for k, v in cnt.most_common(6) if v >= MIN_COUNT]
    if key == "first":
        one = [c for c in cs if c.n == 1]
        return {"one_order": len(one), "likely_by_day": [sum(1 for c in one if c.band == "high" and (c.pday or 99) <= h) for h in range(1, HORIZON + 1)]}
    if key == "cmp":
        def win(a, z):
            new = sum(1 for c in cs if a < (today - c.first).days <= z)
            back = sum(1 for c in cs if (today - c.first).days > z and any(a < (today - d).days <= z for d, *_ in c.orders))
            return new, back
        (n0, b0), (n1, b1) = win(0, 14), win(14, 28)
        return {"new": [n0, n1], "returning": [b0, b1]}
    if key == "far":
        return [{"orders": k, "customers": sum(1 for c in cs if c.n >= k)} for k in (1, 2, 3, 5, 10, 20)]
    if key == "wk":
        wk, hr = [0] * 7, [0] * 24
        for c in cs:
            for d, _, _, _, h in c.orders:
                if (today - d).days <= 365:
                    wk[d.weekday()] += 1
                    hr[h] += 1
        return {"weekday": wk, "hour": hr, "timezone": "shop"}
    if key == "months":
        now_m = today.year * 12 + today.month - 1
        months = [0] * 12
        for c in cs:
            for d, *_ in c.orders:
                m = now_m - (d.year * 12 + d.month - 1)
                if 1 <= m <= 12:
                    months[12 - m] += 1
        labels = [["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][(now_m - 12 + i) % 12] for i in range(12)]
        return {"labels": labels, "orders": months}
    if key == "base":
        return {"new_90d": sum(1 for c in cs if (today - c.first).days <= 90), "came_back": sum(1 for c in cs if c.n >= 2)}
    return None


def dots(base: Base, ids: list[UUID], days: int) -> list[dict]:
    """Country zoom, the Command rules: one dot per customer at their shipping address, the merchant's own map only,
    never sent to NVIDIA. `likely` (green) only when Kumo results exist and the customer is likely to order within `days`."""
    out = []
    for i in ids:
        c = base.cust[i]
        if c.lat is None or c.lng is None:
            continue
        likely = bool(base.sample and c.band == "high" and (c.pday or 99) <= days)
        out.append({"id": str(c.id), "code": c.code, "lat": round(c.lat, 5), "lng": round(c.lng, 5), "city": c.city, "orders": c.n,
                    "last_order": str(c.orders[-1][0]), "likely": likely, "next_day": c.pday if likely else None})
    return out
