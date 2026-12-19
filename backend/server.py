import asyncio
from contextlib import suppress
from datetime import datetime, timezone
import logging
import os

from fastapi import FastAPI, APIRouter
from starlette.middleware.cors import CORSMiddleware

from core.db import client, db, ensure_indexes
from core.errors import install_error_handlers
from core.events import router as events_router
from routes.acknowledgements import router as acknowledgements_router
from routes.ambulance import router as ambulance_router
from routes.auth import router as auth_router
from routes.console import router as console_router
from routes.decisions import router as decisions_router
from routes.hospitals import router as hospitals_router
from routes.incidents import router as incidents_router
from routes.outcomes import router as outcomes_router
from routes.records import router as records_router
from routes.routing import router as routing_router
from routes.simulation import router as simulation_router
from routes.verification import router as verification_router
from routes.ws import router as ws_router
from services.ack_service import sweep_no_response
from uerp.params import NO_RESPONSE_SWEEP_SECONDS

try:  # launched as `backend.server` (the default)
    from backend.clerk_auth import clerk_router
except ModuleNotFoundError:  # launched from inside backend/ as `server`
    from clerk_auth import clerk_router

app = FastAPI(title="SAARTHI", openapi_url="/api/openapi.json", docs_url="/api/docs", redoc_url=None)
install_error_handlers(app)
api_router = APIRouter(prefix="/api")


@api_router.get("/health")
async def health():
    try:
        await db.command("ping")
        db_status = "OK"
    except Exception as exc:
        logging.getLogger(__name__).error("health db ping failed: %s", exc)
        db_status = "UNREACHABLE"
    return {
        "status": "OK" if db_status == "OK" else "DEGRADED",
        "service": "saarthi-backend",
        "database": db_status,
        "demo_mode": True,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


app.include_router(api_router)
app.include_router(clerk_router)
for r in (auth_router, incidents_router, hospitals_router, records_router, events_router, ws_router, console_router,
          acknowledgements_router, ambulance_router, verification_router, decisions_router, routing_router,
          outcomes_router, simulation_router):
    app.include_router(r)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


async def no_response_job():
    while True:
        await asyncio.sleep(NO_RESPONSE_SWEEP_SECONDS)
        try:
            await sweep_no_response()
        except Exception as exc:  # keep the job alive; the next sweep retries
            logging.getLogger(__name__).error("no-response sweep failed: %s", exc)


@app.on_event("startup")
async def start_index_build():
    is_vercel = bool(os.environ.get("VERCEL"))
    app.state.index_task = None if is_vercel else asyncio.create_task(ensure_indexes())
    app.state.sweep_task = None if is_vercel else asyncio.create_task(no_response_job())


@app.on_event("shutdown")
async def shutdown_db_client():
    for task in (app.state.index_task, app.state.sweep_task):
        if task is None:
            continue
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    client.close()
