"""First hosted Kumo run on the UCI demo shop, checked against what really sold (PB0001 02/03).

Pass rule: PASS_RULE.md (written before this ran). Uses the app's own request builder, product rule and client.
Run from backend_v2 with the demo database up:  .venv/bin/python ../experiments/kumo_hosted_uci/backtest.py
The NVIDIA key is read from backend_v2/.env and never printed. Writes results.json next to this file.
"""
import asyncio
import json
import statistics
import sys
import time
import uuid
from collections import defaultdict
from datetime import datetime, time as dtime, timedelta, timezone
from pathlib import Path

import psycopg

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parents[1] / "backend_v2"
sys.path.insert(0, str(BACKEND))
from app.forecast import ACTIVE_DAYS, BATCH, HISTORY_DAYS, eligible_products  # noqa: E402
from app.kumo import FORECAST_DAYS, KumoClient, build_forecast_request, parse_forecast_response  # noqa: E402

DB = "postgresql://postgres@127.0.0.1:54332/terminal_demo"
MERCHANT = uuid.UUID(int=3)
CALLS = 2


def key() -> str:
    for line in (BACKEND / ".env").read_text().splitlines():
        if line.startswith("NVIDIA_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("no NVIDIA_API_KEY in backend_v2/.env")


async def main() -> None:
    today = datetime.combine(datetime.now(timezone.utc).date(), dtime.min, tzinfo=timezone.utc)
    cut = today - timedelta(days=FORECAST_DAYS)          # Kumo sees only sales before this day
    with psycopg.connect(DB) as c:
        rows = c.execute(
            """select l.product_id, l.order_id, l.ordered_at, l.quantity, l.price
               from order_lines l join orders o on o.merchant_id = l.merchant_id and o.id = l.order_id
               where l.merchant_id = %s and l.product_id is not null and o.cancelled_at is null
                 and l.ordered_at >= %s and l.ordered_at < %s""", (MERCHANT, cut - timedelta(days=HISTORY_DAYS), today)).fetchall()
        titles = dict(c.execute("select id::text, title from products where merchant_id = %s", (MERCHANT,)).fetchall())
        families = {str(k): v for k, v in c.execute("select id, product_type from products where merchant_id = %s", (MERCHANT,)).fetchall() if v}
    sales = [{"product_id": p, "order_id": o, "ordered_at": t, "quantity": q, "price": pr} for p, o, t, q, pr in rows]
    before = [s for s in sales if s["ordered_at"] < cut]
    products = eligible_products(before, cut - timedelta(days=ACTIVE_DAYS))[: CALLS * BATCH]
    actual, naive = defaultdict(float), defaultdict(float)
    for s in sales:
        pid = str(s["product_id"])
        if cut <= s["ordered_at"] < cut + timedelta(days=FORECAST_DAYS):
            actual[pid] += float(s["quantity"])
        elif cut - timedelta(days=FORECAST_DAYS) <= s["ordered_at"] < cut:
            naive[pid] += float(s["quantity"])

    client = KumoClient(key(), timeout=180)
    flat = [{**s, "product_id": str(s["product_id"]), "order_id": str(s["order_id"])} for s in before]
    ranges, calls, sent, took = {}, 0, 0, []
    for i in range(0, len(products), BATCH):
        ids, payload = build_forecast_request(flat, [str(p) for p in products[i:i + BATCH]], cut, families)
        body = json.dumps(payload)
        sent += len(body)
        if "customer" in body or "ship_" in body or "email" in body:  # privacy: no customer fields (not an assert: -O skips those)
            raise SystemExit("request holds customer fields; nothing sent")
        t0 = time.monotonic()
        answer = await client.predict(payload)
        took.append(round(time.monotonic() - t0, 1))
        calls += 1
        ranges.update(parse_forecast_response(answer, ids))

    asked = [str(p) for p in products]
    rows_out = []
    for pid in asked:
        r = ranges.get(pid)
        if not r:
            continue
        a = actual.get(pid, 0.0)
        rows_out.append({"product": titles.get(pid, pid), "low": round(r["lower"], 1), "likely": round(r["value"], 1), "high": round(r["upper"], 1),
                         "actual": a, "naive": naive.get(pid, 0.0), "inside": r["lower"] <= a <= r["upper"]})
    answered = len(rows_out) / max(1, len(asked))
    coverage = sum(r["inside"] for r in rows_out) / max(1, len(rows_out))
    mae_k = statistics.median(abs(r["likely"] - r["actual"]) for r in rows_out) if rows_out else None
    mae_n = statistics.median(abs(r["naive"] - r["actual"]) for r in rows_out) if rows_out else None
    checks = {"answered": answered >= 0.95, "range_holds": 0.60 <= coverage <= 0.95, "beats_simple_guess": mae_k is not None and mae_k <= 1.1 * mae_n}
    out = {"run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cut_off": cut.date().isoformat(),
           "window_end": (cut + timedelta(days=FORECAST_DAYS - 1)).date().isoformat(), "asked": len(asked), "answered": len(rows_out),
           "answered_share": round(answered, 3), "range_holds_share": round(coverage, 3), "median_error_kumo": mae_k,
           "median_error_simple_guess": mae_n, "calls": calls, "seconds_per_call": took, "request_bytes": sent,
           "checks": checks, "passed": all(checks.values()), "products": rows_out}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "products"}, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
