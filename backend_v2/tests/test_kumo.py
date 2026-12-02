import asyncio
import json
from datetime import date

import httpx
import pytest

from app.kumo import KumoClient, build_forecast_request, parse_forecast_response


def test_request_uses_only_pre_anchor_sales_and_excludes_personal_fields():
    sales = [
        {"product_id": "p1", "order_id": "o1", "ordered_at": "2024-12-18T10:00:00Z", "quantity": 2, "price": 10, "email": "buyer@example.test", "name": "Ada"},
        {"product_id": "p1", "order_id": "o2", "ordered_at": "2024-12-31T23:00:00Z", "quantity": 1, "price": 10, "address": "1 Private Street"},
        {"product_id": "p1", "order_id": "o3", "ordered_at": "2025-01-01T00:00:00Z", "quantity": 99, "price": 10},
    ]

    ids, payload = build_forecast_request(sales, ["p1"], date(2025, 1, 1))

    serialized = json.dumps(payload)
    assert "buyer@example.test" not in serialized
    assert "Ada" not in serialized
    assert "Private Street" not in serialized
    assert "99.0" not in serialized

    prediction_table = payload["predict"]["related_tables"]["sales_daily"]
    day = prediction_table["columns"].index("sale_date")
    assert all(row[day] < "2025-01-01T00:00:00Z" for row in prediction_table["rows"])
    assert set(ids.values()) == {"p1"}

    context_instances = payload["context"]["instance_table"]["rows"]
    context_anchors = {row[0]: row[1] for row in context_instances}
    assert all(row[1] < "2025-01-01T00:00:00Z" for row in context_instances)
    assert all(
        row[day] < context_anchors[row[0]]
        for row in payload["context"]["related_tables"]["sales_daily"]["rows"]
    )


def test_family_comes_from_the_given_mapping():
    sales = [{"product_id": "p1", "order_id": "o1", "ordered_at": "2024-12-30T10:00:00Z", "quantity": 1, "price": 5}]
    _, payload = build_forecast_request(sales, ["p1"], date(2025, 1, 1), families={"p1": "shirts"})
    families = {row[2] for row in payload["predict"]["related_tables"]["products"]["rows"]}
    assert families == {"shirts"}


def test_parse_forecast_response_returns_nonnegative_quantile_range():
    result = parse_forecast_response(
        {"predictions": [{"id": "7", "quantiles": {"0.1": -2, "0.5": 4, "0.9": 9}}]},
        {"7": "p1"},
    )

    assert result == {"p1": {"lower": 0.0, "value": 4.0, "upper": 9.0}}


def test_parse_forecast_response_rejects_missing_predictions():
    with pytest.raises(ValueError, match="missing prediction"):
        parse_forecast_response({"predictions": []}, {"7": "p1"})


def test_kumo_client_posts_json_with_server_side_bearer_key():
    seen = {}

    async def handler(request):
        seen["authorization"] = request.headers["authorization"]
        seen["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"predictions": []})

    async def run():
        client = KumoClient(
            "unit-test-key",
            endpoint="https://kumo.test/predictions",
            transport=httpx.MockTransport(handler),
        )
        return await client.predict({"model": "kumo-relational"})

    assert asyncio.run(run()) == {"predictions": []}
    assert seen == {
        "authorization": "Bearer unit-test-key",
        "payload": {"model": "kumo-relational"},
    }




# Retries (PB0001 01/01): Kumo busy or down must not lose a run on the first hiccup.

def _client(handler, sleeps, **kw):
    async def sleep(seconds):
        sleeps.append(seconds)
    return KumoClient("unit-test-key", endpoint="https://kumo.test/predictions",
                      transport=httpx.MockTransport(handler), sleep=sleep, **kw)


def _flaky(statuses, headers=None):
    calls = []

    async def handler(request):
        calls.append(request)
        status = statuses[min(len(calls) - 1, len(statuses) - 1)]
        if status == "timeout":
            raise httpx.ReadTimeout("slow", request=request)
        return httpx.Response(status, json={"predictions": []} if status == 200 else {"error": "busy"},
                              headers=(headers or {}) if status != 200 else {})
    return handler, calls


@pytest.mark.parametrize("first", [429, 500, 502, 503, 504, "timeout"])
def test_kumo_retries_busy_errors_and_timeouts(first):
    handler, calls = _flaky([first, first, 200])
    sleeps = []
    assert asyncio.run(_client(handler, sleeps).predict({})) == {"predictions": []}
    assert len(calls) == 3
    assert len(sleeps) == 2 and sleeps[1] > sleeps[0]  # backoff grows


def test_kumo_respects_retry_after():
    handler, _ = _flaky([429, 200], headers={"Retry-After": "7"})
    sleeps = []
    asyncio.run(_client(handler, sleeps).predict({}))
    assert sleeps == [7.0]


def test_kumo_gives_up_after_the_last_try_so_the_run_goes_stale():
    handler, calls = _flaky([503])
    sleeps = []
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(_client(handler, sleeps, attempts=4).predict({}))
    assert len(calls) == 4 and len(sleeps) == 3


@pytest.mark.parametrize("status", [400, 401, 403, 422])
def test_kumo_does_not_retry_errors_that_will_not_change(status):
    handler, calls = _flaky([status])
    sleeps = []
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(_client(handler, sleeps).predict({}))
    assert len(calls) == 1 and sleeps == []


def test_kumo_caps_a_long_retry_after():
    handler, _ = _flaky([429, 200], headers={"Retry-After": "3600"})
    sleeps = []
    asyncio.run(_client(handler, sleeps).predict({}))
    assert sleeps == [60.0]


def test_request_links_the_instance_table_to_exactly_one_table():
    """NVIDIA's API (v1.1, Nov 2026) rejects more than one link out of the instance table (422 invalid-schema,
    found on the first hosted run). Daily sales hang off the product row instead."""
    from app.kumo import SCHEMA
    rels = SCHEMA["relationships"]
    from_instance = [r for r in rels if "source_table" not in r]
    assert len(from_instance) == 1 and from_instance[0]["target_table"] == "products"
    sales = [r for r in rels if r.get("source_table") == "sales_daily"]
    assert len(sales) == 1 and sales[0]["target_table"] == "products"


def test_daily_sales_rows_have_a_simple_row_key_not_a_date():
    """NVIDIA's API (Dec 2026) refuses a date inside a related table's key ("table cannot be represented by SDM",
    found on the first hosted run). Each daily row gets its own id; the date stays as an ordinary column."""
    from datetime import datetime, timezone
    from app.kumo import SCHEMA, build_forecast_request
    sd = SCHEMA["related_tables"]["sales_daily"]
    assert sd["primary_key"] == ["instance_id", "sale_id"]
    assert "sale_date" in sd["columns"]
    t0 = datetime(2026, 9, 1, tzinfo=timezone.utc)
    sales = [{"product_id": "p1", "order_id": f"o{d}", "ordered_at": t0.replace(day=d), "quantity": 2, "price": 1.0} for d in range(1, 29)]
    _, payload = build_forecast_request(sales, ["p1"], datetime(2026, 9, 29, tzinfo=timezone.utc), {})
    for split in ("context", "predict"):
        table = payload[split]["related_tables"]["sales_daily"]
        assert table["columns"][:2] == ["instance_id", "sale_id"]
        keys = [(r[0], r[1]) for r in table["rows"]]
        assert len(keys) == len(set(keys)) and keys


def test_kumo_client_reports_its_tries_and_sends_compact_json():
    """R5: the cost log needs real HTTP tries (retries included) and the bytes on the wire."""
    import json
    handler, calls = _flaky([503, 200])
    seen = []

    def spy(request):
        seen.append(request.content)
        return handler(request)
    client = _client(spy, [])
    payload = {"a": [1, 2], "naïve": "x"}
    asyncio.run(client.predict(payload))
    assert client.attempts_made == 2
    assert seen[0] == json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()


def test_context_labels_never_reach_the_prediction_date():
    """R-S6: every context label window ends on or before the prediction date (no peeking at the answer)."""
    from app.kumo import CONTEXT_OFFSETS, FORECAST_DAYS
    assert min(CONTEXT_OFFSETS) >= FORECAST_DAYS
