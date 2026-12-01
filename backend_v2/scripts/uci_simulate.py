"""Fill the UCI demo shop in with SIMULATED but realistic data (PB0001 02_realistic_demo_shop).

UCI is a real shop's sales, but it has no addresses, stock, warehouses or order details. This engine adds them so
every page can be judged. Owner decision 2026-12-01 (CLAUDE.md "How we build"):
- everything here is simulated, marked as such in the app, and never sent to Kumo;
- nothing simulated counts as proof (backtests use real fields only);
- results are fixed by a seed: the same shop every run.

Parts:
- homes: each customer lives in a real place, drawn with a weight equal to its population (London often, small towns
  sometimes), near the town centre. No street addresses or postcodes are made up.
- stock: two UK warehouses; every product has a supplier (lead time, sometimes late), safety stock, a reorder point and
  a box size, and is restocked like a real online shop while the REAL sales take stock out day by day. Orders ship from
  the warehouse nearest the customer; when it is out, stock moves over from the other one. New products arrive before
  their first sale; products that stopped selling are not reordered, so leftovers stay.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import math
import random
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SEED = "terminal-demo-1"
DATA = Path(__file__).resolve().parents[2] / "experiments" / "kumo_test" / "data" / "clean"


def rng(*key: object) -> random.Random:
    """A random generator fixed by its key: the same customer or product always gets the same draws."""
    return random.Random(int.from_bytes(hashlib.sha256(":".join(map(str, (SEED, *key))).encode()).digest()[:8], "big"))


# ---------------------------------------------------------------- homes

def load_places(path: Path = DATA / "places.csv") -> list[dict]:
    with open(path, newline="") as f:
        return [{**r, "lat": float(r["lat"]), "lng": float(r["lng"]), "population": int(r["population"])} for r in csv.DictReader(f)]


def places_by_country(places: list[dict]) -> dict[str, tuple[list[dict], list[int]]]:
    """Per country: its places and the running total of their populations (for a weighted draw)."""
    out: dict[str, tuple[list[dict], list[int]]] = {}
    for p in sorted(places, key=lambda p: (p["country"], -p["population"], p["city"])):
        items, cum = out.setdefault(p["country"], ([], []))
        items.append(p)
        cum.append((cum[-1] if cum else 0) + p["population"])
    return out


def home_radius_km(population: int) -> float:
    """How far from the centre people of a place live: ~0.6 km for a village, ~12 km for London."""
    return 0.5 + 0.004 * math.sqrt(population)


def draw_home(by_country: dict, country: str, key: str) -> dict | None:
    """A home for `key` (a customer id, or a guest order id) in `country`; None when the country is unknown."""
    found = by_country.get(country)
    if not found:
        return None
    items, cum = found
    r = rng("home", country, key)
    place = items[bisect.bisect_right(cum, r.randrange(cum[-1]))]
    # a point spread evenly over a disc around the centre
    dist, angle = home_radius_km(place["population"]) * math.sqrt(r.random()), r.uniform(0, 2 * math.pi)
    lat = place["lat"] + dist * math.sin(angle) / 111.0
    lng = place["lng"] + dist * math.cos(angle) / (111.0 * max(0.1, math.cos(math.radians(place["lat"]))))
    return {"city": place["city"], "province": place["province"] or None, "country": country, "lat": round(lat, 5), "lng": round(lng, 5)}


def apply_homes(conn, merchant_id, places: list[dict]) -> dict:
    """Give every customer, and every order without a customer, a simulated home. Re-runnable: same result."""
    with conn.transaction():
        return _apply_homes(conn, merchant_id, places)


def _apply_homes(conn, merchant_id, places: list[dict]) -> dict:
    by = places_by_country(places)
    customers = conn.execute("select id, external_id, country from customers where merchant_id = %s", (merchant_id,)).fetchall()
    homes = {}
    rows = []
    for cid, ext, country in customers:
        h = draw_home(by, country, ext)
        homes[cid] = h
        if h:
            rows.append((cid, h["city"], h["province"]))
    _update(conn, "customers", ["id", "city", "province"], ["uuid", "text", "text"], rows, merchant_id)
    orders = conn.execute("select id, external_id, customer_id, ship_country from orders where merchant_id = %s", (merchant_id,)).fetchall()
    rows = []
    for oid, ext, cid, country in orders:
        h = homes.get(cid) if cid else draw_home(by, country, "guest-" + ext)
        if h:
            rows.append((oid, h["city"], h["province"], h["lat"], h["lng"]))
    _update(conn, "orders", ["id", "ship_city", "ship_province", "ship_lat", "ship_lng"], ["uuid", "text", "text", "float8", "float8"], rows, merchant_id)
    return {"customers": sum(1 for h in homes.values() if h), "orders": len(rows)}


def _update(conn, table: str, cols: list[str], types: list[str], rows: list[tuple], merchant_id) -> None:
    """Bulk update by id through a temporary table (fast for 40k rows)."""
    tmp = f"tmp_upd_{table}"
    conn.execute(f"create temporary table {tmp} ({', '.join(f'{c} {t}' for c, t in zip(cols, types))}, primary key (id)) on commit drop")
    with conn.cursor().copy(f"copy {tmp} ({', '.join(cols)}) from stdin") as cp:
        for r in rows:
            cp.write_row(r)
    conn.execute(f"analyze {tmp}")
    sets = ", ".join(f"{c} = t.{c}" for c in cols[1:])
    conn.execute(f"update {table} x set {sets} from {tmp} t where x.merchant_id = %s and x.id = t.id", (merchant_id,))


# ---------------------------------------------------------------- stock

WAREHOUSES = [
    {"key": "main", "name": "Main warehouse, Milton Keynes", "city": "Milton Keynes", "province": "England", "lat": 52.0406, "lng": -0.7594},
    {"key": "north", "name": "North warehouse, Warrington", "city": "Warrington", "province": "England", "lat": 53.3900, "lng": -2.5970},
]
UK = {"United Kingdom"}
BOXES = [1, 6, 12, 24, 48, 96, 144, 288, 576]
SNAPSHOT_DAYS = 28


def nearest_warehouse(lat, lng, country) -> str:
    """UK orders ship from the nearest warehouse; orders abroad (or without a position) from the main one."""
    if country not in UK or lat is None or lng is None:
        return "main"
    return min(WAREHOUSES, key=lambda w: (w["lat"] - lat) ** 2 + ((w["lng"] - lng) * math.cos(math.radians(lat))) ** 2)["key"]


def plan_policy(product_key: str, sales: dict) -> dict:
    """A supplier and reorder rule per warehouse, sized on the product's real demand. sales: {day: {warehouse: units}}."""
    r = rng("policy", product_key)
    first, last = min(sales), max(sales)
    span = (last - first).days + 1
    roll = r.random()
    lead = r.randint(5, 9) if roll < 0.4 else r.randint(10, 21) if roll < 0.8 else r.randint(28, 45)   # local / EU / overseas
    z = r.uniform(1.0, 2.0)                    # how careful the buyer is (safety stock)
    cover = r.uniform(21, 60)                   # how many days one delivery should last
    buffer_days = r.uniform(3, 10)
    out = {"lead": lead}
    for w in {w for day in sales.values() for w in day}:
        daily = [sales.get(first + timedelta(days=i), {}).get(w, 0) for i in range(span)]
        avg = sum(daily) / span
        sd = math.sqrt(sum((x - avg) ** 2 for x in daily) / span)
        box = max([b for b in BOXES if b <= max(1.0, avg * r.uniform(2, 8))])
        qty = max(box, math.ceil(avg * cover / box) * box)
        # safety stock: for the ups and downs of demand, plus a few days' cover for late suppliers (every shop keeps some)
        safety = math.ceil(z * sd * math.sqrt(lead) + avg * buffer_days)
        out[w] = {"avg": avg, "case": box, "qty": qty, "safety": safety, "reorder_at": math.ceil(avg * lead) + safety}
    return out


def simulate_product(product_key: str, sales: dict, policy: dict, last_day: date) -> dict:
    """Day by day from just before the first sale to last_day. Returns receipts, stock per day (last SNAPSHOT_DAYS days),
    stock at the end and what is still on its way."""
    r = rng("run", product_key)
    whs = sorted(k for k in policy if k != "lead")
    first, last_sale = min(sales), max(sales)
    stock = {w: 0 for w in whs}
    arriving: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    on_order = {w: 0 for w in whs}
    receipts = []
    for w in whs:   # first delivery lands a few days before the first sale
        d0 = first - timedelta(days=r.randint(1, 10))
        q = policy[w]["qty"] + math.ceil(policy[w]["safety"] / policy[w]["case"]) * policy[w]["case"]
        stock[w] += q
        receipts.append({"day": d0, "warehouse": w, "qty": q, "kind": "supplier"})
    levels = {}
    day = first
    while day <= last_day:
        for w, q in arriving.pop(day, {}).items():
            stock[w] += q
            on_order[w] -= q
        for w in whs:
            need = sales.get(day, {}).get(w, 0)
            take = min(need, stock[w])
            stock[w] -= take
            short = need - take
            for o in whs:          # the other warehouse sends what it can
                if short and o != w and stock[o] > 0:
                    move = min(short, stock[o])
                    stock[o] -= move
                    short -= move
            if short:              # a sale that really happened: stock must have come from somewhere (rush delivery)
                receipts.append({"day": day, "warehouse": w, "qty": short, "kind": "emergency"})
        if day < last_sale:        # products that stopped selling are not reordered
            for w in whs:
                p = policy[w]
                if stock[w] + on_order[w] <= p["reorder_at"]:
                    late = 1 + (r.uniform(0.3, 1.0) if r.random() < 0.1 else 0)       # 1 in 10 deliveries is late
                    due = day + timedelta(days=max(1, round(policy["lead"] * late)))
                    arriving[due][w] += p["qty"]
                    on_order[w] += p["qty"]
                    receipts.append({"day": due, "warehouse": w, "qty": p["qty"], "kind": "supplier"})
        if (last_day - day).days < SNAPSHOT_DAYS:
            levels[day] = dict(stock)
        day += timedelta(days=1)
    return {"receipts": [x for x in receipts if x["day"] <= last_day or x["kind"] == "supplier"],
            "levels": levels, "stock": stock, "incoming": on_order}


def warehouse_rows(merchant_id) -> list[tuple]:
    """The simulated warehouses as locations rows (source 'sim')."""
    return [(uuid5(merchant_id, "warehouse:" + w["key"]), merchant_id, "sim", w["key"], w["name"], "warehouse", w["city"], w["province"],
             "United Kingdom", w["lat"], w["lng"], True) for w in WAREHOUSES]


def insert_warehouses(conn, merchant_id) -> dict[str, object]:
    for row in warehouse_rows(merchant_id):
        conn.execute("""insert into locations (id, merchant_id, source, external_id, name, kind, city, province, country, lat, lng, fulfills_online_orders)
                        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) on conflict (merchant_id, source, external_id) do nothing""", row)
    return {w["key"]: uuid5(merchant_id, "warehouse:" + w["key"]) for w in WAREHOUSES}


def ship_from(by_country: dict, country: str, customer: str | None, invoice: str) -> str:
    """Which warehouse ships an order: the one nearest the customer's (simulated) home. Same draw as apply_homes."""
    h = draw_home(by_country, country, customer if customer else "guest-" + invoice)
    return nearest_warehouse(h["lat"] if h else None, h["lng"] if h else None, country)


def apply_stock(conn, merchant_id, today: date | None = None) -> dict:
    """Warehouses, which warehouse shipped each order line, stock levels and the last 28 days of snapshots. Re-runnable."""
    with conn.transaction():
        return _apply_stock(conn, merchant_id, today)


def _apply_stock(conn, merchant_id, today):
    m = merchant_id
    last_day = (today or datetime.now(timezone.utc).date()) - timedelta(days=1)
    loc = insert_warehouses(conn, m)
    conn.execute("analyze orders")
    conn.execute("analyze order_lines")
    orders = conn.execute("select id, ship_lat, ship_lng, ship_country from orders where merchant_id = %s", (m,)).fetchall()
    ship = [(oid, loc[nearest_warehouse(lat, lng, c)]) for oid, lat, lng, c in orders]
    conn.execute("create temporary table tmp_ship (order_id uuid primary key, location_id uuid) on commit drop")
    with conn.cursor().copy("copy tmp_ship (order_id, location_id) from stdin") as cp:
        for row in ship:
            cp.write_row(row)
    conn.execute("analyze tmp_ship")   # without it the planner guesses a tiny table and compares every line with every order
    # uci_load already writes the warehouse on each line when it has the places; then this updates nothing (fast)
    moved = conn.execute("""update order_lines l set location_id = t.location_id from tmp_ship t
                    where l.merchant_id = %s and l.order_id = t.order_id and l.location_id is distinct from t.location_id""", (m,)).rowcount
    conn.execute("delete from locations where merchant_id = %s and source = 'uci' and not exists "
                 "(select 1 from order_lines l where l.merchant_id = locations.merchant_id and l.location_id = locations.id)", (m,))
    key_of = {v: k for k, v in loc.items()}
    sales: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for pid, day, lid, units in conn.execute(
            """select l.product_id, (l.ordered_at at time zone 'utc')::date, l.location_id, sum(l.quantity)::int
               from order_lines l join orders o on o.merchant_id = l.merchant_id and o.id = l.order_id and o.cancelled_at is null
               where l.merchant_id = %s and l.product_id is not null and l.quantity > 0 group by 1, 2, 3""", (m,)):
        sales[pid][day][key_of[lid]] += units
    variants = dict(conn.execute("select product_id, id from product_variants where merchant_id = %s", (m,)).fetchall())
    ext = dict(conn.execute("select id, external_id from products where merchant_id = %s", (m,)).fetchall())
    levels, snaps, emergencies, deliveries, rushed, sold = [], [], 0, 0, 0, 0
    for pid, per_day in sales.items():
        vid = variants.get(pid)
        if vid is None:
            continue
        key = ext[pid]
        run = simulate_product(key, per_day, plan_policy(key, per_day), last_day)
        emergencies += sum(1 for x in run["receipts"] if x["kind"] == "emergency")
        rushed += sum(x["qty"] for x in run["receipts"] if x["kind"] == "emergency")
        sold += sum(sum(d.values()) for d in per_day.values())
        deliveries += sum(1 for x in run["receipts"] if x["kind"] == "supplier")
        for w, q in run["stock"].items():
            levels.append((m, "sim", f"{key}:{w}", vid, loc[w], q, q, run["incoming"][w]))
        for d, st in run["levels"].items():
            for w, q in st.items():
                snaps.append((m, "sim", f"{key}:{w}:{d.isoformat()}", vid, loc[w], d, q, q))
    conn.execute("delete from inventory_snapshots where merchant_id = %s and source = 'sim'", (m,))
    conn.execute("delete from inventory_levels where merchant_id = %s and source = 'sim'", (m,))
    with conn.cursor().copy("copy inventory_levels (merchant_id, source, external_id, variant_id, location_id, available, on_hand, incoming) from stdin") as cp:
        for row in levels:
            cp.write_row(row)
    with conn.cursor().copy("copy inventory_snapshots (merchant_id, source, external_id, variant_id, location_id, snapshot_date, available, on_hand) from stdin") as cp:
        for row in snaps:
            cp.write_row(row)
    return {"levels": len(levels), "snapshots": len(snaps), "deliveries": deliveries, "emergencies": emergencies,
            "fill_rate": round(1 - rushed / sold, 4) if sold else None, "lines_moved": moved}


def uuid5(merchant_id, name: str):
    import uuid
    return uuid.uuid5(merchant_id, name)
