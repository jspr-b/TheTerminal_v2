"""Realistic demo shop (PB0001 02): real places, population-weighted homes, a stock engine like a real online shop."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from uci_places import COUNTRY_ISO, build_places  # noqa: E402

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
