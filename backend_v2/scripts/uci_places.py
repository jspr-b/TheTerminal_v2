"""Real places with real populations for the UCI demo shop (PB0001 02/01).

Source: GeoNames cities500 (every place with 500+ people) and admin1 codes, CC BY 4.0, https://www.geonames.org.
Used only to give simulated customers a realistic home town: big cities often, small towns sometimes,
in proportion to how many people live there.

Usage: python scripts/uci_places.py   (downloads ~14 MB, writes experiments/kumo_test/data/clean/places.csv, git-ignored)
"""
from __future__ import annotations

import csv
import io
import urllib.request
import zipfile
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "experiments" / "kumo_test" / "data" / "clean"
URL = "https://download.geonames.org/export/dump/"

# UCI's country names -> ISO codes. Names that are not one country ("Unspecified", "European Community",
# "West Indies") are left out on purpose: those customers keep their country and get no made-up city.
COUNTRY_ISO: dict[str, list[str]] = {
    "United Kingdom": ["GB"], "EIRE": ["IE"], "Germany": ["DE"], "France": ["FR"], "Netherlands": ["NL"], "Spain": ["ES"],
    "Switzerland": ["CH"], "Belgium": ["BE"], "Portugal": ["PT"], "Australia": ["AU"], "Channel Islands": ["JE", "GG"],
    "Italy": ["IT"], "Sweden": ["SE"], "Norway": ["NO"], "Cyprus": ["CY"], "Finland": ["FI"], "Austria": ["AT"],
    "Denmark": ["DK"], "Greece": ["GR"], "Poland": ["PL"], "Japan": ["JP"], "United Arab Emirates": ["AE"], "USA": ["US"],
    "Israel": ["IL"], "Hong Kong": ["HK"], "Singapore": ["SG"], "Malta": ["MT"], "Canada": ["CA"], "Iceland": ["IS"],
    "RSA": ["ZA"], "Lithuania": ["LT"], "Bahrain": ["BH"], "Brazil": ["BR"], "Thailand": ["TH"], "Lebanon": ["LB"],
    "Korea": ["KR"], "Bermuda": ["BM"], "Nigeria": ["NG"], "Czech Republic": ["CZ"], "Saudi Arabia": ["SA"],
}
# Neighbourhoods of a city (PPLX) would count its people twice; historical, abandoned and destroyed places are not homes.
SKIP_CODES = {"PPLX", "PPLH", "PPLQ", "PPLW", "PPLCH"}
FIELDS = ["country", "city", "province", "lat", "lng", "population"]


def build_places(city_lines, admin1_lines, countries: set[str]) -> list[dict]:
    """Places with a population, per UCI country name. city_lines: GeoNames cities500 rows (tab separated)."""
    admin1 = {}
    for line in admin1_lines:
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2:
            admin1[parts[0]] = parts[1]
    wanted = {iso: name for name in countries for iso in COUNTRY_ISO.get(name, [])}
    out = []
    for line in city_lines:
        c = line.rstrip("\n").split("\t")
        if len(c) < 15 or c[8] not in wanted or c[7] in SKIP_CODES:
            continue
        pop = int(c[14] or 0)
        if pop <= 0:
            continue
        out.append({"country": wanted[c[8]], "city": c[1], "province": admin1.get(f"{c[8]}.{c[10]}"),
                    "lat": float(c[4]), "lng": float(c[5]), "population": pop})
    return out


def main() -> None:
    def get(name: str) -> bytes:
        with urllib.request.urlopen(URL + name, timeout=120) as r:
            return r.read()

    with zipfile.ZipFile(io.BytesIO(get("cities500.zip"))) as z:
        cities = z.read("cities500.txt").decode("utf-8").splitlines()
    admin1 = get("admin1CodesASCII.txt").decode("utf-8").splitlines()
    with open(DATA / "customers.csv", newline="") as f:
        countries = {r["country"] for r in csv.DictReader(f)}
    with open(DATA / "sales.csv", newline="") as f:
        countries |= {r["country"] for r in csv.DictReader(f)}
    places = build_places(cities, admin1, countries)
    with open(DATA / "places.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(places)
    print(f"{len(places)} places in {len({p['country'] for p in places})} countries -> {DATA / 'places.csv'}")


if __name__ == "__main__":
    main()
