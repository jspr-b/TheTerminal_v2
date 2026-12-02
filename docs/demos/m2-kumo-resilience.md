# Demo: Kumo survives being busy or down (PB0001 sequence 02), 2026-12-02

## What you can see
Products page on the UCI demo shop: every best seller has a real Kumo 14-day range ("likely, 14 days").
Screenshot: taken in the browser after the run below.

## Measured
| Check | Result |
|---|---|
| Hosted Kumo run through the app (UCI shop, 4,707 products) | done: 2,686 products, 17 HTTP calls, 51.0 MB, 27.7 s, 0 errors |
| Backtest before (RESULT.md, cut-off 2026-11-17) | 85% of real sales inside the range; closer than the simple guess on 224 of 320 |
| Backend tests | 494 passed, 2 skipped |
| Safety checks broken on purpose (sabotage) | 15 of 16 caught; the 1 not caught is harmless (see 06_iterate) |

## What the sequence added
- Kumo busy or slow: retries with growing waits, respects NVIDIA's "wait" signal, max 60 s per wait.
- At most 20 calls per run (setting, 1-500); best sellers first; products past the limit keep their last range, marked stale.
- A run never hangs: 10-minute limit, and any crash marks it failed so old ranges show as stale.
- Cost per run is logged: real HTTP calls and bytes sent.
- Kumo never runs without the shop owner's yes.

## What broke / still open
- The local demo database is rebuilt on every restart, so saved predictions disappear until Kumo runs again.
  The nightly run (sequence 06, task 01) fixes this.
- Not built yet (later tasks): retry network drops, keep paid batches when a later batch fails, refuse a second run
  while one runs (06/01).
