"""Made-up demo data for a local run without Nango or Kumo keys. Local database only.

Prints a dev token for the demo user. The merchant is named "Demo store (made-up data)" so it can
never be mistaken for a real store.
"""
import json
import os
import pathlib
import random
import time
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import psycopg

URL, SECRET = os.environ["DATABASE_URL"], os.environ["SUPABASE_JWT_SECRET"]
if "127.0.0.1" not in URL and "localhost" not in URL:
    raise SystemExit("demo_seed only writes to a local database")

M, U = uuid.UUID(int=1), uuid.UUID(int=2)
rnd = random.Random(7)
NOW = datetime.now(timezone.utc)
LOCATIONS = [("Rotterdam warehouse", "warehouse", "Rotterdam", "Netherlands", 51.92, 4.48),
             ("Berlin store", "store", "Berlin", "Germany", 52.52, 13.40),
             ("Lyon warehouse", "warehouse", "Lyon", "France", 45.76, 4.84)]
CITIES = [("Amsterdam", "Netherlands", 40), ("Rotterdam", "Netherlands", 22), ("Utrecht", "Netherlands", 16), ("Brussels", "Belgium", 18),
          ("Paris", "France", 44), ("Lyon", "France", 14), ("London", "United Kingdom", 48), ("Berlin", "Germany", 34),
          ("Hamburg", "Germany", 15), ("Munich", "Germany", 19), ("Vienna", "Austria", 10), ("Milan", "Italy", 12),
          ("Copenhagen", "Denmark", 7), ("Prague", "Czechia", 2)]  # Prague stays under the small-number rule
# Made-up addresses for the demo map: city centre, postcode prefix, street names. Not real people.
CENTRES = {"Amsterdam": (52.370, 4.895, "10", "NL"), "Rotterdam": (51.921, 4.478, "30", "NL"), "Utrecht": (52.091, 5.121, "35", "NL"),
           "Brussels": (50.847, 4.357, "10", "BE"), "Paris": (48.857, 2.352, "750", "FR"), "Lyon": (45.760, 4.835, "6900", "FR"),
           "London": (51.512, -0.120, "W1", "GB"), "Berlin": (52.520, 13.405, "10", "DE"), "Hamburg": (53.553, 9.993, "20", "DE"),
           "Munich": (48.137, 11.576, "80", "DE"), "Vienna": (48.208, 16.373, "10", "AT"), "Milan": (45.464, 9.190, "201", "IT"),
           "Copenhagen": (55.676, 12.568, "1", "DK"), "Prague": (50.087, 14.421, "110", "CZ")}
STREETS = {"NL": ["Lindenstraat", "Kastanjelaan", "Molenweg", "Havenkade", "Tulpstraat"], "BE": ["Rue des Tilleuls", "Avenue du Parc", "Rue Haute"],
           "FR": ["Rue des Lilas", "Rue du Marché", "Avenue des Tilleuls", "Rue de la Gare", "Boulevard du Parc"], "GB": ["Elm Street", "Mill Lane", "Park Road", "Church Walk"],
           "DE": ["Lindenstraße", "Bergweg", "Gartenstraße", "Schulstraße"], "AT": ["Lindengasse", "Kirchengasse"], "IT": ["Via dei Tigli", "Via Roma"],
           "DK": ["Lindevej", "Skolegade"], "CZ": ["Lipová", "Školní"]}


# Map positions for demo customers: neighbourhood points in each city, each checked against the map's water
# (scripts/demo_points.json, [lng, lat]). Every address gets its own point, so customers spread over the city.
POINTS = json.loads((pathlib.Path(__file__).with_name("demo_points.json")).read_text())
_used: dict[str, int] = {}


def address(city, rnd):
    """A made-up street and postcode, at the city's next unused land point."""
    _, _, prefix, cc = CENTRES[city]
    pts = POINTS[city]
    n = _used.get(city, 0)
    _used[city] = n + 1
    lng, lat = pts[n] if n < len(pts) else rnd.choice(pts)
    street = f"{rnd.choice(STREETS[cc])} {rnd.randint(1, 140)}" if cc in ("NL", "DE", "AT", "IT", "DK", "CZ") else f"{rnd.randint(1, 140)} {rnd.choice(STREETS[cc])}"
    zip_ = {"NL": lambda: f"{prefix}{rnd.randint(10, 99)} {rnd.choice('ABCDEFGHJK')}{rnd.choice('ABCDEFGHJK')}", "FR": lambda: f"{prefix}{rnd.randint(1, 20):02d}",
            "GB": lambda: f"{prefix} {rnd.randint(1, 9)}{rnd.choice('ABDEFGHJ')}{rnd.choice('ABDEFGHJ')}"}.get(cc, lambda: f"{prefix}{rnd.randint(10, 99)}")()
    return {"ship_address1": street, "ship_zip": zip_, "ship_lat": lat, "ship_lng": lng}


PRODUCTS = [("Linen Shirt", "Shirts", (96.4, 130, 163.2), ["S", "M", "L"]), ("Canvas Tote", "Bags", (110, 150, 189.6), ["One size"]),
            ("Wool Scarf", "Accessories", (30, 44, 61), ["One size"]), ("Leather Belt", "Accessories", (18, 25, 37), ["85 cm", "95 cm"]),
            ("Denim Jacket", "Outerwear", (22, 31, 45), ["S", "M", "L"]), ("Limited Print", "Art", None, ["A2"]),
            ("Cotton Tee", "Shirts", (120, 158, 205), ["S", "M", "L"]), ("Oxford Shirt", "Shirts", (42, 60, 84), ["S", "M", "L"]),
            ("Market Bag", "Bags", (30, 41, 58), ["One size"]), ("Card Holder", "Accessories", (38, 55, 77), ["One size"]),
            ("Bucket Hat", "Accessories", (19, 28, 40), ["S/M", "L/XL"]), ("Rain Shell", "Outerwear", (14, 21, 31), ["S", "M", "L"]),
            ("Merino Crew", "Knitwear", (30, 44, 63), ["S", "M", "L"]), ("Knit Beanie", "Knitwear", (33, 47, 66), ["One size"]),
            ("Silk Tie", "Accessories", (12, 18, 27), ["One size"]), ("Poster Set", "Art", (6, 10, 16), ["A3"])]
PICK = [130, 150, 44, 25, 31, 2, 158, 60, 41, 55, 28, 21, 44, 47, 18, 10]  # order mix roughly matches the ranges
# Products often bought together (index -> partner, chance): gives the basket galaxy its shape.
PARTNERS = {0: [(1, .3), (3, .08)], 6: [(1, .2), (4, .1)], 12: [(13, .35)], 4: [(3, .12)], 7: [(14, .25)], 9: [(3, .15)], 8: [(1, .2)],
            10: [(11, .2)], 13: [(2, .2)], 15: [(5, .5)]}


def ins(c, table, **cols):
    c.execute(f"insert into {table} ({', '.join(cols)}) values ({', '.join(['%s'] * len(cols))})", list(cols.values()))


with psycopg.connect(URL, autocommit=True) as c:
    ins(c, "auth.users", id=U, email="demo@example.test")
    ins(c, "merchants", id=M, name="Demo store (made-up data)", status="active", currency="EUR")
    ins(c, "merchant_users", merchant_id=M, user_id=U)
    ins(c, "merchant_integrations", merchant_id=M, provider="shopify", nango_connection_id="demo", status="synced", last_sync_at=NOW - timedelta(hours=2))
    locs = []
    for i, (name, kind, city, country, lat, lng) in enumerate(LOCATIONS):
        lid = uuid.uuid4()
        locs.append(lid)
        ins(c, "locations", id=lid, merchant_id=M, source="shopify", external_id=f"l{i}", name=name, kind=kind, city=city, country=country, lat=lat, lng=lng)
    run = uuid.uuid4()
    ins(c, "kumo_runs", id=run, merchant_id=M, model="relational", query_name="demand_14d", status="done", trigger="schedule",
        created_at=NOW - timedelta(days=1), finished_at=NOW - timedelta(days=1), endpoint="hosted")
    past = []  # two older runs, so the product page has a track record
    for ago in (34, 19):
        rid = uuid.uuid4()
        past.append((rid, NOW - timedelta(days=ago)))
        ins(c, "kumo_runs", id=rid, merchant_id=M, model="relational", query_name="demand_14d", status="done", trigger="schedule",
            created_at=NOW - timedelta(days=ago), finished_at=NOW - timedelta(days=ago), endpoint="hosted")
    products = []
    for i, (title, ptype, rng, sizes) in enumerate(PRODUCTS):
        pid = uuid.uuid4()
        products.append(pid)
        ins(c, "products", id=pid, merchant_id=M, source="shopify", external_id=f"p{i}", title=title, product_type=ptype, status="active")
        for k, size in enumerate(sizes):
            vid = uuid.uuid4()
            ins(c, "product_variants", id=vid, merchant_id=M, source="shopify", external_id=f"v{i}-{k}", product_id=pid, title=size, sku=f"{title[:3].upper()}-{size[:3].upper()}", price=40)
            for j, lid in enumerate(locs):
                ins(c, "inventory_levels", merchant_id=M, source="shopify", external_id=f"i{i}-{k}-{j}", variant_id=vid, location_id=lid, available=rnd.randint(2, 40))
        if rng:
            ins(c, "predictions", merchant_id=M, run_id=run, model="relational", model_version="kumo-relational", entity_type="product", entity_id=pid,
                target="demand_14d", horizon_days=14, lower=rng[0], value=rng[1], upper=rng[2], generated_at=NOW - timedelta(days=1))
            for rid, when in past:
                f = rnd.uniform(.8, 1.15)
                ins(c, "predictions", merchant_id=M, run_id=rid, model="relational", model_version="kumo-relational", entity_type="product", entity_id=pid,
                    target="demand_14d", horizon_days=14, lower=rng[0] * f, value=rng[1] * f, upper=rng[2] * f, generated_at=when)
    n = 0
    for city, country, weight in CITIES:
        customers = [uuid.uuid4() for _ in range(max(2, weight // 2))]
        home = {cid: address(city, rnd) for cid in customers}
        second = {cid: address(city, rnd) for cid in customers if rnd.random() < .15}   # some also ship to a second address (work)
        if len(customers) > 4:  # one pair of accounts at the same address: "ordered before, with another account"
            home[customers[1]] = dict(home[customers[0]], ship_address1=home[customers[0]]["ship_address1"].upper())
        for cid in customers:
            ins(c, "customers", id=cid, merchant_id=M, source="shopify", external_id=f"c{cid}", city=city, country=country)
        for _ in range(int(weight * 6.4)):  # about 60 days of orders
            n += 1
            oid, when = uuid.uuid4(), NOW - timedelta(days=rnd.uniform(0.2, 60))
            first = rnd.choices(range(len(products)), weights=PICK)[0]
            lines = [products[first]]
            for partner, chance in PARTNERS.get(first, []):
                if rnd.random() < chance:
                    lines.append(products[partner])
            if rnd.random() < .06:
                lines.append(rnd.choices(products, weights=PICK)[0])
            who = rnd.choice(customers)
            where = second[who] if who in second and rnd.random() < .3 else home[who]
            ins(c, "orders", id=oid, merchant_id=M, source="shopify", external_id=f"o{n}", customer_id=who, ordered_at=when,
                total=40 * len(lines), currency="EUR", ship_city=city, ship_country=country, **where)
            for k, pid in enumerate(dict.fromkeys(lines)):
                ins(c, "order_lines", merchant_id=M, source="shopify", external_id=f"ol{n}-{k}", order_id=oid, product_id=pid, quantity=rnd.randint(1, 2), price=40, ordered_at=when)
            if rnd.random() < .04:  # a few returns, so the product facts are not all zero
                rid = uuid.uuid4()
                ins(c, "refunds", id=rid, merchant_id=M, source="shopify", external_id=f"r{n}", order_id=oid, refunded_at=when + timedelta(days=rnd.uniform(2, 9)), restock=True)
                ins(c, "refund_lines", merchant_id=M, source="shopify", external_id=f"rl{n}", refund_id=rid, product_id=lines[0], quantity=1)
    print(jwt.encode({"sub": str(U), "aud": "authenticated", "exp": int(time.time()) + 7 * 86400}, SECRET, algorithm="HS256"))
