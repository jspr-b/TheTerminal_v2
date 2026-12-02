---
fest_type: task
fest_id: 01_real_places.md
fest_name: real_places
fest_parent: 22_realistic_demo_shop
fest_order: 1
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T19:59:45.938192+01:00
fest_updated: 2026-12-01T20:01:14.258675+01:00
fest_tracking: true
---


# Task: real places

## Objective

Real places and populations for every country in the UCI shop (GeoNames cities500, CC BY 4.0): city, province, lat/lng, population. Small towns (500+ people) included.

## Requirements

- [x] Script builds the places file from GeoNames, re-runnable
- [x] UCI country names mapped to ISO codes; unknown countries ('Unspecified', 'European Community', 'West Indies') stay without a city
- [x] Test with a small fixture

## Findings

- `backend_v2/scripts/uci_places.py` downloads GeoNames cities500 + admin1 (CC BY 4.0) and writes
  experiments/kumo_test/data/clean/places.csv (git-ignored, 6 MB): 107,422 places in 40 countries.
- UK: 5,215 places, 69.8 million people in total (UK reality ~68 million), London 12.8%; thousands of places under 2,000 people.
- Neighbourhoods (PPLX) and historical/abandoned places are skipped so nobody is counted twice.
- tests/test_uci_simulate.py (2). Sabotage: keeping neighbourhoods fails; keeping 0-population places fails.
  (Test and script were written in one step, so RED was shown with the sabotage runs instead.)

## Done When

- [x] All requirements met