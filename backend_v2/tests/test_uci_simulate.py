"""Realistic demo shop (PB0001 02): real places, population-weighted homes, a stock engine like a real online shop."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from uci_places import COUNTRY_ISO, build_places  # noqa: E402
from uci_simulate import WAREHOUSES, apply_homes, apply_stock, draw_home, home_radius_km, nearest_warehouse, places_by_country, plan_policy, simulate_product  # noqa: E402
from datetime import date, timedelta  # noqa: E402
import uuid  # noqa: E402
from test_api import db  # noqa: F401,E402  (fixture)
from test_uci_load import CUSTOMERS, PRODUCTS, SALES  # noqa: E402
from uci_load import load_uci  # noqa: E402
import math  # noqa: E402

# GeoNames cities500 columns: id, name, ascii, alt, lat, lng, class, code, cc, cc2, admin1, admin2, admin3, admin4, population, ...
def geo(name, lat, lng, cc, admin1, pop, code="PPL"):
    return "\t".join(["1", name, name, "", str(lat), str(lng), "P", code, cc, "", admin1, "", "", "", str(pop), "", "", "Europe/London", "2020-01-01"])


CITIES = [
    geo("London", 51.50853, -0.12574, "GB", "ENG", 8961989, "PPLC"),
    geo("Tiny Village", 52.1, -1.2, "GB", "ENG", 512),
    geo("Nowhere", 52.2, -1.3, "GB", "ENG", 0),           # no population: never a home
    geo("Islington", 51.53, -0.10, "GB", "ENG", 206125, "PPLX"),  # part of London: would count Londoners twice
    geo("Berlin", 52.52437, 13.41053, "DE", "16", 3426354, "PPLC"),
    geo("Lyon", 45.74846, 4.84671, "FR", "84", 522969),
]
ADMIN1 = ["GB.ENG\tEngland\tEngland\t6269131", "DE.16\tBerlin\tBerlin\t2950157", "FR.84\tAuvergne-Rhone-Alpes\tAuvergne-Rhone-Alpes\t11071623"]


def test_places_keep_real_populations_and_small_towns_and_name_provinces():
    places = build_places(CITIES, ADMIN1, {"United Kingdom", "Germany"})
    names = {(p["country"], p["city"]): p for p in places}
    assert set(names) == {("United Kingdom", "London"), ("United Kingdom", "Tiny Village"), ("Germany", "Berlin")}
    assert names[("United Kingdom", "Tiny Village")]["population"] == 512
    assert names[("United Kingdom", "London")]["province"] == "England"


def test_uci_country_names_map_to_iso_and_unknown_ones_get_no_city():
    assert COUNTRY_ISO["EIRE"] == ["IE"] and COUNTRY_ISO["RSA"] == ["ZA"] and COUNTRY_ISO["USA"] == ["US"]
    assert set(COUNTRY_ISO["Channel Islands"]) == {"JE", "GG"}
    for unknown in ("Unspecified", "European Community", "West Indies"):
        assert unknown not in COUNTRY_ISO
    assert build_places(CITIES, ADMIN1, {"Unspecified"}) == []



# Homes (02/02): weighted by how many people live in a place; small towns included; same customer, same home.

PLACES = [
    {"country": "United Kingdom", "city": "Big City", "province": "England", "lat": 51.5, "lng": -0.1, "population": 1_000_000},
    {"country": "United Kingdom", "city": "Town", "province": "England", "lat": 53.0, "lng": -2.0, "population": 100_000},
    {"country": "United Kingdom", "city": "Village", "province": "Wales", "lat": 52.0, "lng": -3.5, "population": 1_000},
    {"country": "Germany", "city": "Berlin", "province": "Berlin", "lat": 52.5, "lng": 13.4, "population": 3_400_000},
]


def test_homes_follow_population_and_small_places_still_appear():
    by = places_by_country(PLACES)
    homes = [draw_home(by, "United Kingdom", f"c{i}") for i in range(20000)]
    share = {c: sum(h["city"] == c for h in homes) / len(homes) for c in ("Big City", "Town", "Village")}
    assert abs(share["Big City"] - 1_000_000 / 1_101_000) < 0.02
    assert abs(share["Town"] - 100_000 / 1_101_000) < 0.01
    assert share["Village"] * len(homes) >= 5          # rare, but there


def test_a_customer_always_gets_the_same_home_in_their_own_country():
    by = places_by_country(PLACES)
    assert draw_home(by, "United Kingdom", "13085") == draw_home(by, "United Kingdom", "13085")
    assert draw_home(by, "Germany", "12347")["city"] == "Berlin"
    assert draw_home(by, "Unspecified", "x") is None    # unknown country: no made-up city


def test_home_sits_near_the_town_centre_bigger_towns_spread_wider():
    by = places_by_country(PLACES)
    for i in range(500):
        h = draw_home(by, "United Kingdom", f"d{i}")
        place = next(p for p in PLACES if p["city"] == h["city"])
        km = math.hypot((h["lat"] - place["lat"]) * 111, (h["lng"] - place["lng"]) * 111 * math.cos(math.radians(place["lat"])))
        assert km <= home_radius_km(place["population"]) + 0.01
    assert home_radius_km(1_000_000) > home_radius_km(1_000) > 0


def uci_shop(db, tmp_path, places=None):  # noqa: F811
    for name, text in (("products.csv", PRODUCTS), ("customers.csv", CUSTOMERS), ("sales.csv", SALES)):
        (tmp_path / name).write_text(text)
    m = uuid.uuid4()
    load_uci(db, tmp_path, m, places=places)
    return m


def test_homes_in_the_database_same_city_per_customer_guests_too_and_no_streets(db, tmp_path):  # noqa: F811
    m = uci_shop(db, tmp_path)
    try:
        apply_homes(db, m, PLACES)
        rows = db.execute("""select o.external_id, c.external_id, o.ship_city, o.ship_lat, o.ship_zip, o.ship_address1, c.city
                             from orders o left join customers c on c.id = o.customer_id where o.merchant_id = %s order by 1""", (m,)).fetchall()
        by = {r[0]: r for r in rows}
        home = draw_home(places_by_country(PLACES), "United Kingdom", "13085")
        assert (by["500001"][2], by["500001"][3]) == (home["city"], home["lat"]) == (by["500001"][6], home["lat"])  # the customer's own home
        assert by["500002"][1] is None and by["500002"][2] is not None          # a guest order still has a town
        assert by["500003"][2] is None                                          # Iceland: no places given -> no made-up city
        assert all(r[4] is None and r[5] is None for r in rows)                  # no made-up postcodes or streets
        first = db.execute("select ship_city, ship_lat from orders where merchant_id = %s order by external_id", (m,)).fetchall()
        apply_homes(db, m, PLACES)
        assert db.execute("select ship_city, ship_lat from orders where merchant_id = %s order by external_id", (m,)).fetchall() == first
    finally:
        db.execute("delete from merchants where id = %s", (m,))



# Stock engine (02/03): behaves like a real online shop, driven by the real sales.

def steady(days=400, per_day=5, start=date(2025, 1, 1), wh="main"):
    """A product that sells per_day units every day from `start`."""
    return {start + timedelta(days=i): {wh: per_day} for i in range(days)}


def test_stock_never_goes_negative_and_restocks_arrive_in_whole_boxes():
    sales = steady()
    pol = plan_policy("p1", sales)
    run = simulate_product("p1", sales, pol, last_day=date(2025, 1, 1) + timedelta(days=399))
    assert all(v >= 0 for day in run["levels"].values() for v in day.values())
    deliveries = [r for r in run["receipts"] if r["kind"] == "supplier"]
    assert len(deliveries) >= 5
    assert all(r["qty"] % pol["main"]["case"] == 0 for r in deliveries)


def test_the_reorder_policy_keeps_up_like_a_good_shop():
    """Fill rate: share of units sold straight from stock. Good shops reach 95%+; a late container may still cause a gap."""
    sales = steady()
    for key in ("p1", "p5", "p6", "p7"):
        run = simulate_product(key, sales, plan_policy(key, sales), last_day=date(2025, 1, 1) + timedelta(days=399))
        rushed = sum(r["qty"] for r in run["receipts"] if r["kind"] == "emergency")
        assert 1 - rushed / 2000 >= 0.95, (key, rushed)


def test_a_new_product_is_stocked_before_its_first_sale():
    sales = steady(start=date(2025, 6, 1), days=100)
    run = simulate_product("p2", sales, plan_policy("p2", sales), last_day=date(2025, 6, 1) + timedelta(days=99))
    first = min(r["day"] for r in run["receipts"])
    assert first < date(2025, 6, 1)


def test_a_discontinued_product_is_not_reordered_after_its_last_sale_and_may_keep_leftovers():
    sales = steady(days=200)
    last_day = date(2025, 1, 1) + timedelta(days=399)       # 200 quiet days at the end
    run = simulate_product("p3", sales, plan_policy("p3", sales), last_day=last_day)
    last_sale = max(sales)
    assert all(r["day"] <= last_sale + timedelta(days=60) for r in run["receipts"])   # only orders placed before it stopped
    assert run["incoming"] == {"main": 0}


def test_the_same_product_always_gets_the_same_supplier_and_history():
    sales = steady(days=120)
    a = simulate_product("p4", sales, plan_policy("p4", sales), last_day=date(2025, 4, 30))
    b = simulate_product("p4", sales, plan_policy("p4", sales), last_day=date(2025, 4, 30))
    assert a == b


def test_orders_ship_from_the_nearest_warehouse():
    north = next(w for w in WAREHOUSES if w["key"] == "north")
    assert nearest_warehouse(53.48, -2.24, "United Kingdom") == "north"    # Manchester
    assert nearest_warehouse(51.50, -0.12, "United Kingdom") == "main"     # London
    assert nearest_warehouse(52.5, 13.4, "Germany") == "main"              # abroad: the main warehouse
    assert nearest_warehouse(None, None, "United Kingdom") == "main"
    assert north["city"]


def test_stock_in_the_database_two_warehouses_every_line_shipped_from_one(db, tmp_path):  # noqa: F811
    m = uci_shop(db, tmp_path)
    try:
        apply_homes(db, m, PLACES)
        apply_stock(db, m)
        locs = db.execute("select name, kind, source, lat is not null from locations where merchant_id = %s order by name", (m,)).fetchall()
        assert len(locs) == 2 and all(l[1] == "warehouse" and l[2] == "sim" and l[3] for l in locs)
        assert db.execute("select count(*) from order_lines where merchant_id = %s and location_id is null", (m,)).fetchone()[0] == 0
        levels = db.execute("select count(*), min(on_hand), bool_and(available = on_hand) from inventory_levels where merchant_id = %s", (m,)).fetchone()
        assert levels[0] >= 3 and levels[1] >= 0 and levels[2]
        first = db.execute("select variant_id, location_id, on_hand, incoming from inventory_levels where merchant_id = %s order by 1, 2", (m,)).fetchall()
        apply_stock(db, m)
        assert db.execute("select variant_id, location_id, on_hand, incoming from inventory_levels where merchant_id = %s order by 1, 2", (m,)).fetchall() == first
    finally:
        db.execute("delete from merchants where id = %s", (m,))


def test_loading_with_places_writes_the_warehouse_on_each_line_so_nothing_is_rewritten_later(db, tmp_path):  # noqa: F811
    """1M order lines took 7 minutes to rewrite; with places the loader writes the warehouse directly."""
    north = [{"country": "United Kingdom", "city": "Manchester", "province": "England", "lat": 53.48, "lng": -2.24, "population": 550_000}]
    m = uci_shop(db, tmp_path, places=north)
    try:
        assert db.execute("select count(*) from order_lines where merchant_id = %s and location_id is null", (m,)).fetchone()[0] == 0
        apply_homes(db, m, north)
        assert apply_stock(db, m)["lines_moved"] == 0
        shipped = dict(db.execute("""select o.ship_country, min(l.name) from order_lines ol join orders o on o.id = ol.order_id
                                     join locations l on l.id = ol.location_id where ol.merchant_id = %s group by 1""", (m,)).fetchall())
        assert shipped == {"United Kingdom": "North warehouse, Warrington", "Iceland": "Main warehouse, Milton Keynes"}
        assert db.execute("select count(*) from locations where merchant_id = %s", (m,)).fetchone()[0] == 2
    finally:
        db.execute("delete from merchants where id = %s", (m,))
