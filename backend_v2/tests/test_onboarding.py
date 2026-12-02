"""Onboarding (owner-approved docs/mockups/onboarding.html): store name + Connect -> Shopify's Allow (through Nango)
-> the shop is created, imported and, only with the owner's OK, forecast by Kumo. Nango and Kumo are faked here."""
import uuid

import pytest

from test_api import FakeSource, auth, client, db  # noqa: F401  (fixtures)
from app.main import app, get_kumo, get_kumo_optional, get_nango_auth
from app.onboarding import normalize_shop


class FakeNangoAuth:
    def __init__(self):
        self.connections: dict[str, dict] = {}
        self.sessions: list[tuple] = []

    async def create_session(self, user_id: str, shop: str) -> dict:
        self.sessions.append((user_id, shop))
        return {"token": "session-token", "expires_at": "2030-01-01T00:00:00Z"}

    async def connection(self, connection_id: str) -> dict | None:
        return self.connections.get(connection_id)


class FakeKumo:
    def __init__(self):
        self.calls = 0

    async def predict(self, payload):
        self.calls += 1
        rows = payload["predict"]["instance_table"]["rows"]
        return {"predictions": [{"id": str(r[0]), "row_index": i, "prediction": 5.0, "quantiles": {"0.1": 2.0, "0.5": 5.0, "0.9": 9.0}}
                                for i, r in enumerate(rows)]}


@pytest.fixture
def user(db):  # noqa: F811
    u = uuid.uuid4()
    db.execute("insert into auth.users (id, email) values (%s, %s)", (u, f"{u}@example.test"))
    yield u
    db.execute("delete from merchants where id in (select merchant_id from merchant_users where user_id = %s)", (u,))
    db.execute("delete from auth.users where id = %s", (u,))


@pytest.fixture
def onboard(client):  # noqa: F811
    nango, kumo = FakeNangoAuth(), FakeKumo()
    app.dependency_overrides[get_nango_auth] = lambda: nango
    app.dependency_overrides[get_kumo] = lambda: kumo
    app.dependency_overrides[get_kumo_optional] = lambda: kumo
    client.source["now"] = FakeSource("on")
    client.nango, client.kumo = nango, kumo
    return client


def connect(c, user, conn_id="conn-1", shop="my-store", consent=True, owner=None):
    c.nango.connections[conn_id] = {"integration": "shopify", "end_user_id": str(owner or user), "shop": shop}
    return c.post("/onboarding/complete", json={"connection_id": conn_id, "kumo_consent": consent}, headers=auth(user))


@pytest.mark.parametrize("raw,clean", [("my-store", "my-store"), ("My-Store.myshopify.com", "my-store"),
                                       ("https://my-store.myshopify.com/admin", "my-store"), ("  shop1 ", "shop1")])
def test_store_names_are_cleaned(raw, clean):
    assert normalize_shop(raw) == clean


@pytest.mark.parametrize("bad", ["", "a", "my store", "evil.com/x", "../x", "x" * 70, "shop?x=1"])
def test_bad_store_names_are_refused(bad):
    with pytest.raises(ValueError):
        normalize_shop(bad)


def test_session_needs_login_and_a_valid_store(onboard, user):
    assert onboard.post("/onboarding/session", json={"shop": "my-store"}).status_code == 401
    assert onboard.post("/onboarding/session", json={"shop": "bad name"}, headers=auth(user)).status_code == 422
    r = onboard.post("/onboarding/session", json={"shop": "My-Store.myshopify.com"}, headers=auth(user))
    assert r.status_code == 200 and r.json()["token"] == "session-token"
    assert onboard.nango.sessions == [(str(user), "my-store")]


def test_connecting_creates_the_shop_imports_it_and_runs_kumo(onboard, user, db):
    r = connect(onboard, user)
    assert r.status_code == 200, r.text
    m = r.json()["merchant_id"]
    assert db.execute("select 1 from merchant_users where merchant_id = %s and user_id = %s", (m, user)).fetchone()
    assert db.execute("select count(*) from products where merchant_id = %s", (m,)).fetchone()[0] == 1
    assert db.execute("select kumo_consent from merchants where id = %s", (m,)).fetchone()[0] is True
    s = onboard.get(f"/merchants/{m}/onboarding-status", headers=auth(user)).json()
    assert s["shop"] == "my-store" and s["import_status"] == "synced" and s["products"] == 1 and s["kumo_consent"] is True
    assert s["kumo_status"] in ("done", "skipped")  # the fake shop has one 2024 order: too few recent sales


def test_no_kumo_without_the_owners_ok(onboard, user, db):
    m = connect(onboard, user, consent=False).json()["merchant_id"]
    assert db.execute("select count(*) from kumo_runs where merchant_id = %s", (m,)).fetchone()[0] == 0
    assert onboard.kumo.calls == 0
    assert onboard.get(f"/merchants/{m}/onboarding-status", headers=auth(user)).json()["kumo_status"] == "off"


def test_someone_elses_connection_is_refused(onboard, user):
    r = connect(onboard, user, owner=uuid.uuid4())
    assert r.status_code == 403
    onboard.nango.connections["c2"] = {"integration": "google-ads", "end_user_id": str(user), "shop": None}
    assert onboard.post("/onboarding/complete", json={"connection_id": "c2", "kumo_consent": True}, headers=auth(user)).status_code == 400
    assert onboard.post("/onboarding/complete", json={"connection_id": "missing", "kumo_consent": True}, headers=auth(user)).status_code == 404


def test_connecting_twice_reuses_the_shop(onboard, user):
    a = connect(onboard, user).json()["merchant_id"]
    b = connect(onboard, user).json()["merchant_id"]
    assert a == b
    assert [s["id"] for s in onboard.get("/me/merchants", headers=auth(user)).json()].count(a) == 1


def test_my_shops_lists_only_my_own(onboard, user, db):
    other = uuid.uuid4()
    db.execute("insert into auth.users (id, email) values (%s, %s)", (other, f"{other}@example.test"))
    try:
        mine = connect(onboard, user).json()["merchant_id"]
        theirs = connect(onboard, other, conn_id="conn-other", shop="their-store").json()["merchant_id"]
        ids = [s["id"] for s in onboard.get("/me/merchants", headers=auth(user)).json()]
        assert mine in ids and theirs not in ids
        assert onboard.get(f"/merchants/{theirs}/onboarding-status", headers=auth(user)).status_code == 403
    finally:
        db.execute("delete from merchants where id in (select merchant_id from merchant_users where user_id = %s)", (other,))
        db.execute("delete from auth.users where id = %s", (other,))


def test_the_owner_can_change_the_kumo_choice_later(onboard, user, db):
    m = connect(onboard, user, consent=False).json()["merchant_id"]
    r = onboard.put(f"/merchants/{m}/kumo-consent", json={"kumo_consent": True}, headers=auth(user))
    assert r.status_code == 200
    assert db.execute("select kumo_consent from merchants where id = %s", (m,)).fetchone()[0] is True


def test_kumo_cannot_be_started_by_hand_without_the_owners_ok(onboard, user, db):
    """Privacy rule: nothing goes to NVIDIA Kumo before the owner says yes, also not through the manual run button."""
    m = connect(onboard, user, consent=False).json()["merchant_id"]
    calls = onboard.kumo.calls
    r = onboard.post(f"/merchants/{m}/forecasts", headers=auth(user))
    assert r.status_code == 409
    assert onboard.kumo.calls == calls
    onboard.put(f"/merchants/{m}/kumo-consent", json={"kumo_consent": True}, headers=auth(user))
    assert onboard.post(f"/merchants/{m}/forecasts", headers=auth(user)).status_code == 202


def test_onboarding_run_uses_the_configured_call_budget(onboard, user, monkeypatch):
    """R4: the run after Allow obeys kumo_max_calls_per_run like the manual run, not a hard-coded 20."""
    from app import onboarding
    from app.config import Settings, get_settings
    seen = {}

    async def spy(svc, kumo, merchant, **kw):
        seen.update(kw)
    monkeypatch.setattr(onboarding, "run_demand_forecast", spy)
    app.dependency_overrides[get_settings] = lambda: Settings(nvidia_api_key="x", kumo_max_calls_per_run=7)
    assert connect(onboard, user).status_code == 200
    assert seen.get("max_calls") == 7
