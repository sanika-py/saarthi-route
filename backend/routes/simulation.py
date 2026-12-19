"""Simulation and evaluation routes (Step 10). Runs seeded B1–B5 vs PROPOSED UERP 2.0 comparison."""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from core import clock
from core.db import db
from core.rbac import actor_of, require_role
from models import AuditEvent, Role
from services.audit_service import audit
from simulation.failures import ALL_FAILURE_INJECTORS, INJECTOR_DESCRIPTIONS
from simulation.runner import LIMITATIONS, run_evaluation

router = APIRouter(prefix="/api")
RUNNERS = (Role.ADMIN, Role.DISPATCHER)
READERS = (Role.DISPATCHER, Role.MEDICAL_CONTROL, Role.ADMIN)


class SimulationRunIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int = Field(default=42, ge=0, le=999999)
    failure_injectors: Optional[list[str]] = None


@router.get("/simulation/injectors")
async def list_injectors(member: dict = Depends(require_role(*READERS))):
    return {
        "injectors": [{"id": k, "description": INJECTOR_DESCRIPTIONS[k]} for k in ALL_FAILURE_INJECTORS],
        "limitations": LIMITATIONS,
    }


@router.post("/simulation/run", status_code=201)
async def run_simulation(body: SimulationRunIn, member: dict = Depends(require_role(*RUNNERS))):
    run_id = f"SIM-{uuid.uuid4().hex[:10]}"
    out = run_evaluation(seed=body.seed, failure_injectors=body.failure_injectors)
    doc = {
        "run_id": run_id,
        "created_at": clock.now(),
        "run_by": actor_of(member),
        "version": 1,
        **out,
    }
    await db.simulation_runs.insert_one({**doc, "_id": run_id})
    await audit(
        AuditEvent(
            actor=actor_of(member),
            action="SIMULATION_RUN",
            entity=f"simulation/{run_id}",
            after={"seed": body.seed, "scenario_count": out["scenario_count"]},
        )
    )
    return {**doc, "created_at": doc["created_at"].isoformat()}


@router.get("/simulation/results")
async def get_simulation_results(member: dict = Depends(require_role(*READERS))):
    docs = await db.simulation_runs.find({}, {"_id": 0}).sort("created_at", -1).to_list(20)
    return {"runs": docs, "limitations": LIMITATIONS}
