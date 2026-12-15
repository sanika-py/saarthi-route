import re
from pathlib import Path

from pydantic import BaseModel

from models import ALL_MODELS
from simulation.ground_truth import SIM_GROUND_TRUTH_COLLECTION

BACKEND = Path(__file__).resolve().parents[2]
FORBIDDEN_ID_FIELDS = re.compile(r"aadhaar|aadhar|abha|health_id|uid_number", re.I)
GROUND_TRUTH = re.compile(r"sim_ground_truth|SIM_GROUND_TRUTH|ground_truth")
ISOLATED_DIRS = ["uerp", "services", "routes", "core", "models", "seed", "routing"]


def _field_names(model, seen=None):
    seen = seen or set()
    names = set()
    for name, field in model.model_fields.items():
        names.add(name)
        ann = field.annotation
        for t in [ann, *getattr(ann, "__args__", ())]:
            if isinstance(t, type) and issubclass(t, BaseModel) and t not in seen:
                seen.add(t)
                names |= _field_names(t, seen)
    return names


def _py_files(dirs):
    for d in dirs:
        yield from (BACKEND / d).rglob("*.py") if (BACKEND / d).exists() else []


def test_no_national_id_fields_in_schema():
    for name, model in ALL_MODELS.items():
        bad = [f for f in _field_names(model) if FORBIDDEN_ID_FIELDS.search(f)]
        assert not bad, f"{name}: {bad}"


def test_no_national_id_fields_in_seed_or_code():
    files = list(_py_files(ISOLATED_DIRS)) + list((BACKEND / "seed").glob("*.json")) + [BACKEND / "server.py"]
    hits = [str(f) for f in files if FORBIDDEN_ID_FIELDS.search(f.read_text())]
    assert not hits, hits


def test_ground_truth_constant():
    assert SIM_GROUND_TRUTH_COLLECTION == "sim_ground_truth"


def test_engine_and_services_never_reference_ground_truth():
    scanned = list(_py_files(ISOLATED_DIRS)) + [BACKEND / "server.py"]
    hits = [str(f) for f in scanned if GROUND_TRUTH.search(f.read_text())]
    assert not hits, f"ground-truth reference outside simulation/: {hits}"
