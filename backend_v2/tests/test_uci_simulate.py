"""Realistic demo shop (PB0001 02): real places, population-weighted homes, a stock engine like a real online shop."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from uci_places import COUNTRY_ISO, build_places  # noqa: E402
from uci_simulate import apply_homes, draw_home, home_radius_km, places_by_country  # noqa: E402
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


def uci_shop(db, tmp_path):  # noqa: F811
    for name, text in (("products.csv", PRODUCTS), ("customers.csv", CUSTOMERS), ("sales.csv", SALES)):
        (tmp_path / name).write_text(text)
    m = uuid.uuid4()
    load_uci(db, tmp_path, m)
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
