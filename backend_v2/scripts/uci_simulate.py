"""Fill the UCI demo shop in with SIMULATED but realistic data (PB0001 02_realistic_demo_shop).

UCI is a real shop's sales, but it has no addresses, stock, warehouses or order details. This engine adds them so
every page can be judged. Owner decision 2026-12-01 (CLAUDE.md "How we build"):
- everything here is simulated, marked as such in the app, and never sent to Kumo;
- nothing simulated counts as proof (backtests use real fields only);
- results are fixed by a seed: the same shop every run.

Parts:
- homes: each customer lives in a real place, drawn with a weight equal to its population (London often, small towns
  sometimes), near the town centre. No street addresses or postcodes are made up.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import math
import random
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
    conn.execute(f"create temporary table {tmp} ({', '.join(f'{c} {t}' for c, t in zip(cols, types))}) on commit drop")
    with conn.cursor().copy(f"copy {tmp} ({', '.join(cols)}) from stdin") as cp:
        for r in rows:
            cp.write_row(r)
    sets = ", ".join(f"{c} = t.{c}" for c in cols[1:])
    conn.execute(f"update {table} x set {sets} from {tmp} t where x.merchant_id = %s and x.id = t.id", (merchant_id,))
