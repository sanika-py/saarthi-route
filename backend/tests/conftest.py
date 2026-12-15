import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
load_dotenv(BACKEND / ".env")
# Every test runs against a separate database per test process; the app database is never touched.
base = os.environ.setdefault("SAARTHI_BASE_DB_NAME", os.environ["DB_NAME"])
os.environ["DB_NAME"] = f"{base}_{os.environ.get('PYTEST_XDIST_WORKER', 'main')}_pytest"
