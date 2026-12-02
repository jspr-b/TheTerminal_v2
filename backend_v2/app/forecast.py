"""14-day demand per product from hosted Kumo. Kumo only, no fallback model: on failure forecasts go stale."""
import asyncio
import json
import logging
import time
from collections import defaultdict
from datetime import datetime, time as dtime, timedelta, timezone
from typing import Any, Mapping, Protocol
from uuid import UUID

from .kumo import FORECAST_DAYS, build_forecast_request, parse_forecast_response
from .ontology import DEMAND_QUERY, OntologyService

log = logging.getLogger(__name__)

# Provisional, set from the backtest (RESULT.md): products with 0-2 orders in a window had 181% error.
# A product needs this many separate orders in the last ACTIVE_DAYS to get a number. Still open in PLAN.md.
MIN_ORDERS = 3
ACTIVE_DAYS = 56
# Oldest history the request can use: the 364-day context anchor plus its 56 days of rows.
HISTORY_DAYS = 430
# Products per Kumo call. Six context rows each stays under Kumo's 1,000 context-row default.
BATCH = 160
MAX_CALLS_PER_RUN = 20
# One run may take at most this long (retries and waits included); past it the run fails and forecasts go stale.
RUN_DEADLINE_S = 600


class Forecaster(Protocol):
    async def predict(self, payload: Mapping[str, Any]) -> Mapping[str, Any]: ...


def eligible_products(sales: list[dict], since: datetime) -> list[UUID]:
    """Products with enough recent orders, most orders first, so a call budget covers best sellers."""
    orders: dict[UUID, set] = defaultdict(set)
    for s in sales:
        if s["ordered_at"] >= since:
            orders[s["product_id"]].add(s["order_id"])
    return sorted((p for p, o in orders.items() if len(o) >= MIN_ORDERS), key=lambda p: (-len(orders[p]), str(p)))


def wire_bytes(payload: Mapping[str, Any]) -> int:
    """Bytes of the request body exactly as KumoClient sends it (compact UTF-8 JSON)."""
    return len(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode())


async def run_demand_forecast(svc: OntologyService, kumo: Forecaster, merchant_id: UUID, trigger: str = "manual_admin",
                              max_calls: int = MAX_CALLS_PER_RUN, deadline_s: float = RUN_DEADLINE_S) -> None:
    """Forecast products with enough recent sales, using only orders before today (UTC).

    At most max_calls Kumo calls: best sellers go first; products past the budget keep their last range, marked
    stale. The whole run has a deadline. Any failure, cancel included, marks the run failed so forecasts go stale;
    a run is never left 'running'. Calls (HTTP tries, retries included) and bytes sent are recorded per run.
    """
    run = await svc.start_kumo_run(merchant_id, DEMAND_QUERY, trigger)
    started = time.monotonic()
    cost = {"calls": 0, "bytes": 0}
    try:
        async with asyncio.timeout(deadline_s):
            status, rows = await _forecast(svc, kumo, merchant_id, run, max_calls, cost)
    except BaseException as exc:  # cancel too: never leave the run 'running'
        log.exception("kumo demand run failed: merchant=%s", merchant_id)
        await asyncio.shield(svc.finish_kumo_run(merchant_id, run, "failed", latency_ms=int((time.monotonic() - started) * 1000),
                                                 error=type(exc).__name__, calls=cost["calls"], payload_bytes=cost["bytes"]))
        if not isinstance(exc, Exception):
            raise
        return
    took = int((time.monotonic() - started) * 1000)
    await svc.finish_kumo_run(merchant_id, run, status, rows=rows, latency_ms=took, calls=cost["calls"], payload_bytes=cost["bytes"])
    log.info("kumo demand run: merchant=%s status=%s products=%d calls=%d bytes=%d ms=%d", merchant_id, status, rows, cost["calls"], cost["bytes"], took)


async def _forecast(svc: OntologyService, kumo: Forecaster, merchant_id: UUID, run: UUID, max_calls: int, cost: dict) -> tuple[str, int]:
    today = datetime.combine(datetime.now(timezone.utc).date(), dtime.min, tzinfo=timezone.utc)
    sales = await svc.sales_history(merchant_id, today - timedelta(days=HISTORY_DAYS), today)
    eligible = eligible_products(sales, today - timedelta(days=ACTIVE_DAYS))
    products = eligible[: max(0, max_calls) * BATCH]
    if not products:
        return "skipped", 0
    families = {str(k): v for k, v in (await svc.product_families(merchant_id)).items() if v}
    rows = [{**s, "product_id": str(s["product_id"]), "order_id": str(s["order_id"])} for s in sales]
    ranges: dict[UUID, dict] = {}
    for i in range(0, len(products), BATCH):
        ids, payload = build_forecast_request(rows, [str(p) for p in products[i:i + BATCH]], today, families)
        cost["bytes"] += wire_bytes(payload)
        before = getattr(kumo, "attempts_made", None)
        try:
            answer = await kumo.predict(payload)
        finally:
            after = getattr(kumo, "attempts_made", None)
            cost["calls"] += after - before if isinstance(before, int) and isinstance(after, int) else 1
        ranges.update({UUID(pid): r for pid, r in parse_forecast_response(answer, ids).items()})
    await svc.save_predictions(merchant_id, run, DEMAND_QUERY, FORECAST_DAYS, ranges)
    await svc.carry_forward_predictions(merchant_id, run, DEMAND_QUERY, eligible[len(products):])
    return "done", len(ranges)
