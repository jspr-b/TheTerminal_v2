import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID

import jwt
from pydantic import BaseModel
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from .catalog import APP_NAMES, LIVE_STATUSES, PAGES, PROVIDER_APP, connected_apps, page_sections
from .config import Settings, get_settings
from .forecast import Forecaster, run_demand_forecast
from .gpu import GpuWorker, GpuWorkerClient, run_anomalies, run_store_totals
from .importer import run_import
from .kumo import KumoClient
from .kumo_local import LocalKumo
from .nango import NangoClient, RecordSource
from .onboarding import NangoAuth, NangoAuthClient, connect_shop, import_then_forecast, normalize_shop
from .ontology import MIN_SHARED_ORDERS, PAIR_DAYS, OntologyService
from . import people
from .schemas import CommandOut, Connections, CustomerRegions, ForecastStarted, Health, ImportJobOut, ImportStarted, LocationOut, OrderCities, PageState, ProductDetail, ProductOut, ProductPairs, ProductsOverview, StoreSummary, DataSource, TrackRecord, CityCustomers, CustomerDots, CustomerCard

logging.basicConfig(level=logging.INFO)
bearer = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    pool = AsyncConnectionPool(get_settings().database_url, open=False, kwargs={"row_factory": dict_row})
    await pool.open(wait=True)
    app.state.service = OntologyService(pool)
    # People page: build its cache in the background so the first visit is fast (never blocks start-up)
    warm = asyncio.create_task(people.warm(app.state.service, get_settings().people_sample_kumo))
    yield
    warm.cancel()
    await pool.close()


app = FastAPI(title="The Terminal", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_methods=["*"], allow_headers=["*"])


def get_service(request: Request) -> OntologyService:
    return request.app.state.service


def get_record_source(settings: Annotated[Settings, Depends(get_settings)]) -> RecordSource:
    if not settings.nango_secret_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Nango is not configured")
    return NangoClient(settings.nango_secret_key, settings.nango_host)


_local_kumo = LocalKumo()  # one per process: the weights load once, on first use


def get_kumo(settings: Annotated[Settings, Depends(get_settings)]) -> Forecaster:
    if settings.kumo_runtime == "local":
        return _local_kumo
    if not settings.nvidia_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Kumo is not configured")
    return KumoClient(settings.nvidia_api_key)


Service = Annotated[OntologyService, Depends(get_service)]


def current_user(creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)], settings: Annotated[Settings, Depends(get_settings)]) -> UUID:
    failed = HTTPException(status.HTTP_401_UNAUTHORIZED, "Login required")
    if creds is None:
        raise failed
    try:
        claims = jwt.decode(creds.credentials, settings.supabase_jwt_secret, algorithms=["HS256"], audience="authenticated", options={"require": ["exp", "sub"]})
        return UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise failed from None


async def merchant_access(merchant_id: UUID, user: Annotated[UUID, Depends(current_user)], svc: Service) -> UUID:
    if not await svc.is_member(merchant_id, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No access to this merchant")
    return merchant_id


Merchant = Annotated[UUID, Depends(merchant_access)]
User = Annotated[UUID, Depends(current_user)]


def get_nango_auth(settings: Annotated[Settings, Depends(get_settings)]) -> NangoAuth:
    if not settings.nango_secret_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Nango is not configured")
    return NangoAuthClient(settings.nango_secret_key, settings.nango_host)


def get_kumo_optional(settings: Annotated[Settings, Depends(get_settings)]) -> Forecaster | None:
    """Kumo for the run right after onboarding; None when Kumo is not configured (the shop still imports)."""
    try:
        return get_kumo(settings)
    except HTTPException:
        return None


class ShopIn(BaseModel):
    shop: str


class ConnectIn(BaseModel):
    connection_id: str
    kumo_consent: bool = False


class ConsentIn(BaseModel):
    kumo_consent: bool


@app.post("/onboarding/session")
async def onboarding_session(body: ShopIn, user: User, nango: Annotated[NangoAuth, Depends(get_nango_auth)]) -> dict:
    """A short-lived ticket for Nango's window, which opens Shopify's "Allow" for this store."""
    try:
        shop = normalize_shop(body.shop)
    except ValueError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "That is not a Shopify store name") from None
    return {**await nango.create_session(str(user), shop), "shop": shop}


@app.post("/onboarding/complete")
async def onboarding_complete(body: ConnectIn, user: User, svc: Service, tasks: BackgroundTasks,
                              nango: Annotated[NangoAuth, Depends(get_nango_auth)],
                              source: Annotated[RecordSource, Depends(get_record_source)],
                              kumo: Annotated[Forecaster | None, Depends(get_kumo_optional)],
                              settings: Annotated[Settings, Depends(get_settings)]) -> dict:
    """After "Allow": check with Nango that this connection is this user's Shopify store, then create and import it."""
    conn = await nango.connection(body.connection_id)
    if conn is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Connection not found")
    if conn.get("end_user_id") != str(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This connection belongs to someone else")
    if conn.get("integration") != "shopify":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Not a Shopify connection")
    try:
        merchant, integration = await connect_shop(svc, user, body.connection_id, conn, body.kumo_consent)
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No valid store name on this connection") from None
    tasks.add_task(import_then_forecast, svc, source, kumo, merchant, integration, max_calls=settings.kumo_max_calls_per_run)
    return {"merchant_id": str(merchant)}


@app.get("/me/merchants")
async def my_merchants(user: User, svc: Service) -> list[dict]:
    return [{"id": str(m["id"]), "name": m["name"], "shop": m["shop_domain"]} for m in await svc.my_merchants(user)]


@app.get("/merchants/{merchant_id}/onboarding-status")
async def onboarding_status(merchant: Merchant, svc: Service) -> dict:
    return await svc.onboarding_status(merchant)


@app.put("/merchants/{merchant_id}/kumo-consent")
async def kumo_consent(body: ConsentIn, merchant: Merchant, svc: Service) -> dict:
    await svc.set_kumo_consent(merchant, body.kumo_consent)
    return {"kumo_consent": body.kumo_consent}


@app.get("/health", response_model=Health)
async def health() -> Health:
    return Health(status="ok")


@app.get("/merchants/{merchant_id}/command", response_model=CommandOut)
async def command(merchant: Merchant, svc: Service) -> dict:
    return await svc.command_view(merchant)


SUMMARY_DAYS = 14


@app.get("/merchants/{merchant_id}/data-source", response_model=DataSource)
async def data_source(merchant: Merchant, svc: Service) -> dict:
    """Name of the data's source (Shopify, UCI) and whether stock data exists, for honest labels."""
    return await svc.data_source(merchant)


@app.get("/merchants/{merchant_id}/command/summary", response_model=StoreSummary)
async def command_summary(merchant: Merchant, svc: Service) -> dict:
    """'Your store' on Command: orders, revenue, units, customers. Exact Shopify data, no forecasts."""
    return await svc.store_summary(merchant, SUMMARY_DAYS)


@app.get("/merchants/{merchant_id}/products", response_model=list[ProductOut])
async def products(merchant: Merchant, svc: Service) -> list[dict]:
    return await svc.list_products(merchant)


@app.get("/merchants/{merchant_id}/locations", response_model=list[LocationOut])
async def locations(merchant: Merchant, svc: Service) -> list[dict]:
    return await svc.list_locations(merchant)


@app.get("/merchants/{merchant_id}/imports", response_model=list[ImportJobOut])
async def imports(merchant: Merchant, svc: Service) -> list[dict]:
    return await svc.list_import_jobs(merchant)


@app.post("/merchants/{merchant_id}/integrations/{integration_id}/import", response_model=ImportStarted, status_code=status.HTTP_202_ACCEPTED)
async def start_import(integration_id: UUID, merchant: Merchant, svc: Service, source: Annotated[RecordSource, Depends(get_record_source)], tasks: BackgroundTasks) -> ImportStarted:
    integration = await svc.get_integration(merchant, integration_id)
    if integration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Integration not found")
    tasks.add_task(run_import, svc, source, merchant, integration)
    return ImportStarted(integration_id=integration_id, status="importing")


@app.post("/merchants/{merchant_id}/forecasts", response_model=ForecastStarted, status_code=status.HTTP_202_ACCEPTED)
async def start_forecast(merchant: Merchant, svc: Service, kumo: Annotated[Forecaster, Depends(get_kumo)], tasks: BackgroundTasks,
                         settings: Annotated[Settings, Depends(get_settings)]) -> ForecastStarted:
    # privacy rule: nothing goes to NVIDIA Kumo before the shop owner said yes (onboarding or Connections)
    if not await svc.kumo_consent(merchant):
        raise HTTPException(status.HTTP_409_CONFLICT, "Predictions are off for this shop: the owner has not said yes to NVIDIA Kumo")
    tasks.add_task(run_demand_forecast, svc, kumo, merchant, max_calls=settings.kumo_max_calls_per_run)
    return ForecastStarted(status="forecasting")


SettingsDep = Annotated[Settings, Depends(get_settings)]


async def merchant_apps(merchant: UUID, svc: OntologyService) -> list[str]:
    return sorted(connected_apps(await svc.list_integrations(merchant)), key=list(APP_NAMES).index)


@app.get("/merchants/{merchant_id}/pages/{page}", response_model=PageState)
async def page_state(page: str, merchant: Merchant, svc: Service, settings: SettingsDep) -> dict:
    """What each section of a page can show right now: ready, or why not."""
    if page not in PAGES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown page")
    apps = await merchant_apps(merchant, svc)
    return {"page": page, "connected": apps, "sections": page_sections(page, set(apps), gpu_ready=bool(settings.kumo_gpu_url))}


MIN_COUNT = 5  # small-number rule: a city with fewer orders or customers than this is never shown
RECENT_DAYS = 14


@app.get("/merchants/{merchant_id}/orders/cities", response_model=OrderCities)
async def order_cities(merchant: Merchant, svc: Service) -> dict:
    """Exact orders per ship city, last 14 days, cities under the small-number rule left out. Frames the Command globe."""
    rows = await svc.orders_per_city(merchant, RECENT_DAYS, MIN_COUNT)
    return {"days": RECENT_DAYS, "min_count": MIN_COUNT, "cities": [{**r, "orders": int(r["value"])} for r in rows]}


@app.get("/merchants/{merchant_id}/products/overview", response_model=ProductsOverview)
async def products_overview(merchant: Merchant, svc: Service) -> dict:
    """The Products page. Registered before /products/{product_id} so "overview" is never read as an id."""
    return {"products": await svc.products_overview(merchant)}


MIN_SHARED = MIN_SHARED_ORDERS  # one window and threshold for the galaxy and the product page
PAIR_MAX_NODES = 150   # a browser-sized galaxy: the best sellers of a shop with thousands of products
PAIR_MAX_LINKS = 600


@app.get("/merchants/{merchant_id}/products/pairs", response_model=ProductPairs)
async def product_pairs(merchant: Merchant, svc: Service, product_id: UUID | None = None) -> dict:
    """The basket galaxy: products bought in the same order (exact data). Best sellers only, plus product_id and its partners."""
    return await svc.product_pairs(merchant, PAIR_DAYS, MIN_SHARED, max_nodes=PAIR_MAX_NODES, max_links=PAIR_MAX_LINKS, focus=product_id)


@app.get("/merchants/{merchant_id}/products/track-record", response_model=TrackRecord)
async def track_record(merchant: Merchant, svc: Service) -> dict:
    return await svc.shop_track_record(merchant)


@app.get("/merchants/{merchant_id}/products/{product_id}", response_model=ProductDetail)
async def product_detail(product_id: UUID, merchant: Merchant, svc: Service) -> dict:
    found = await svc.product_detail(merchant, product_id)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return found


@app.get("/merchants/{merchant_id}/customers/dots", response_model=CustomerDots)
async def customer_dots(merchant: Merchant, svc: Service) -> dict:
    """Command: one green dot per customer per shipping address, last 14 days. Merchant only, never sent to NVIDIA."""
    return {"days": RECENT_DAYS, "dots": await svc.customer_dots(merchant, RECENT_DAYS)}


@app.get("/merchants/{merchant_id}/customers/city", response_model=CityCustomers)
async def customers_in_city(merchant: Merchant, svc: Service, city: str, country: str | None = None) -> dict:
    """A city's last 14 days and a card per customer: order facts and shipping addresses; no names, emails or phones."""
    return await svc.customers_in_city(merchant, city, country, RECENT_DAYS)


@app.get("/merchants/{merchant_id}/customers/regions", response_model=CustomerRegions)
async def customer_regions(merchant: Merchant, svc: Service) -> dict:
    """Customers as groups per city. Small cities are counted in `hidden`, never listed."""
    rows = await svc.customers_per_city(merchant)
    shown = [r for r in rows if r["customers"] >= MIN_COUNT]
    return {"min_count": MIN_COUNT, "hidden": sum(r["customers"] for r in rows if r["customers"] < MIN_COUNT), "regions": shown}


@app.get("/merchants/{merchant_id}/customers/{customer_id}", response_model=CustomerCard)
async def customer_card(merchant: Merchant, svc: Service, customer_id: UUID) -> dict:
    """What a green dot opens: one customer of this shop, from their orders. No names, emails or phones."""
    card = await svc.customer_card(merchant, customer_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return card


# ---------------- People page (docs/people-panels.md). Kumo parts are "not_run" unless PEOPLE_SAMPLE_KUMO=1 (local only).
Window = Literal["all", "12m", "6m"]
Theme = Literal["repeat", "spend", "range", "first90"]
Tab = Literal["overview", "return", "products", "customers", "why"]
Days = Annotated[int, Query(ge=1, le=14)]


def _people_meta(base: people.Base) -> dict:
    return {"sample_kumo": base.sample, "kumo_state": "sample" if base.sample else "not_run", "today": str(base.today), "min_count": people.MIN_COUNT}


@app.get("/merchants/{merchant_id}/people/funnel")
async def people_funnel(merchant: Merchant, svc: Service, settings: SettingsDep, theme: Theme = "repeat", window: Window = Query("all", alias="from")) -> dict:
    """Funnel steps for one theme (exact Shopify counts) plus Kumo headline numbers per step; dock cards for every theme."""
    base = await people.load(svc, merchant, settings.people_sample_kumo)
    steps = people.funnel(base, theme, window)
    dock = []
    for tid, t in people.THEMES.items():
        st = people.funnel(base, tid, window)
        dock.append({"id": tid, "name": t["name"], "q": t["q"], "hero": t["hero"], "first": st[0]["reached"], "second": st[1]["reached"] if len(st) > 1 else 0})
    out = [{k: v for k, v in s.items() if k != "ids"} | people.summary(base, s["ids"]) | {"likely_next_step": people.likely_next_step(base, s["ids"]) if i + 1 < len(steps) else None}
           for i, s in enumerate(steps)]
    return {**_people_meta(base), "theme": theme, "window": window, "name": people.THEMES[theme]["name"], "hero": people.THEMES[theme]["hero"], "steps": out, "themes": dock}


@app.get("/merchants/{merchant_id}/people/globe")
async def people_globe(merchant: Merchant, svc: Service, settings: SettingsDep, window: Window = Query("all", alias="from")) -> dict:
    """Customers per country (countries with fewer than 5 customers are not listed) plus Kumo headline numbers per country."""
    base = await people.load(svc, merchant, settings.people_sample_kumo)
    groups = people.country_groups(base, window)
    shown = sum(len(g["ids"]) for g in groups)
    total = sum(1 for c in base.cust.values() if people._in_window(base, c, window))
    return {**_people_meta(base), "window": window, "hidden": total - shown,
            "countries": [{"iso": g["iso"], "name": g["name"], **people.summary(base, g["ids"])} for g in groups]}


@app.get("/merchants/{merchant_id}/people/steps/{theme}/{step}/{tab}")
async def people_step_tab(merchant: Merchant, svc: Service, settings: SettingsDep, theme: Theme, step: int, tab: Tab,
                          window: Window = Query("all", alias="from"), days: Days = 14) -> dict:
    """One tab of the step panel: the customers who reached this step and not the next one."""
    base = await people.load(svc, merchant, settings.people_sample_kumo)
    steps = people.funnel(base, theme, window)
    if not 0 <= step < len(steps):
        raise HTTPException(status_code=404, detail="No such step")
    s = steps[step]
    if s["stuck"] < people.MIN_COUNT:
        return {**_people_meta(base), "state": "too_few", "group": {"customers": s["stuck"]}, "sections": []}
    return {**_people_meta(base), "state": "ready", "group": people.summary(base, s["ids"]),
            "sections": people.sections(base, s["ids"], "steps", tab, {"days": days})}


@app.get("/merchants/{merchant_id}/people/countries/{iso}/dots")
async def people_country_dots(merchant: Merchant, svc: Service, settings: SettingsDep, iso: str, window: Window = Query("all", alias="from"), days: Days = 14) -> dict:
    """Country zoom: one dot per customer at their ship-to point (merchant only, never sent to NVIDIA)."""
    base = await people.load(svc, merchant, settings.people_sample_kumo)
    g = next((g for g in people.country_groups(base, window) if g["iso"] == iso.upper()), None)
    if g is None:
        raise HTTPException(status_code=404, detail="No such country")
    return {**_people_meta(base), "dots": people.dots(base, g["ids"], days)}


@app.get("/merchants/{merchant_id}/people/countries/{iso}/{tab}")
async def people_country_tab(merchant: Merchant, svc: Service, settings: SettingsDep, iso: str, tab: Tab,
                             window: Window = Query("all", alias="from"), days: Days = 14) -> dict:
    """One tab of the country panel."""
    base = await people.load(svc, merchant, settings.people_sample_kumo)
    g = next((g for g in people.country_groups(base, window) if g["iso"] == iso.upper()), None)
    if g is None:
        raise HTTPException(status_code=404, detail="No such country")
    return {**_people_meta(base), "state": "ready", "group": {"name": g["name"], **people.summary(base, g["ids"])},
            "sections": people.sections(base, g["ids"], "countries", tab, {"days": days})}


@app.get("/merchants/{merchant_id}/connections", response_model=Connections)
async def connections(merchant: Merchant, svc: Service, settings: SettingsDep) -> dict:
    integrations = await svc.list_integrations(merchant)
    apps = [{"app": app_key, "name": name,
             "connected": any(i["status"] in LIVE_STATUSES for i in integrations if PROVIDER_APP.get(i["provider"]) == app_key),
             "integrations": [i for i in integrations if PROVIDER_APP.get(i["provider"]) == app_key]}
            for app_key, name in APP_NAMES.items()]
    kumo = {"hosted": bool(settings.nvidia_api_key), "local": settings.kumo_runtime == "local", "gpu": bool(settings.kumo_gpu_url),
            "last_runs": await svc.latest_kumo_runs(merchant)}
    return {"apps": apps, "kumo": kumo}


def get_gpu(settings: SettingsDep) -> GpuWorker:
    if not settings.kumo_gpu_url:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Kumo Forecast and Anomaly need the GPU worker (KUMO_GPU_URL is not set)")
    return GpuWorkerClient(settings.kumo_gpu_url, anomaly_url=settings.kumo_gpu_anomaly_url)


Gpu = Annotated[GpuWorker, Depends(get_gpu)]


@app.post("/merchants/{merchant_id}/forecasts/store-totals", response_model=ForecastStarted, status_code=status.HTTP_202_ACCEPTED)
async def start_store_totals(merchant: Merchant, svc: Service, gpu: Gpu, tasks: BackgroundTasks) -> ForecastStarted:
    tasks.add_task(run_store_totals, svc, gpu, merchant)
    return ForecastStarted(status="forecasting")


@app.post("/merchants/{merchant_id}/anomalies", response_model=ForecastStarted, status_code=status.HTTP_202_ACCEPTED)
async def start_anomalies(merchant: Merchant, svc: Service, gpu: Gpu, tasks: BackgroundTasks) -> ForecastStarted:
    tasks.add_task(run_anomalies, svc, gpu, merchant)
    return ForecastStarted(status="checking")
