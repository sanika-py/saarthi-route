import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
load_dotenv(BACKEND / ".env")
# Every test runs against a separate database; the app database is never touched.
if not os.environ["DB_NAME"].endswith("_pytest"):
    os.environ["DB_NAME"] = f"{os.environ['DB_NAME']}_{os.getpid()}_pytest"  # one database per test process
