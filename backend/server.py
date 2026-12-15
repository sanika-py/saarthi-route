import asyncio
from contextlib import suppress
from datetime import datetime, timezone
import logging
import os

from fastapi import FastAPI, APIRouter
from starlette.middleware.cors import CORSMiddleware

from core.db import client, db, ensure_indexes

app = FastAPI(title="SAARTHI")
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

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


@app.on_event("startup")
async def start_index_build():
    app.state.index_task = asyncio.create_task(ensure_indexes())


@app.on_event("shutdown")
async def shutdown_db_client():
    app.state.index_task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.index_task
    client.close()
