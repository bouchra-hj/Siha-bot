import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("TABIB_DATA_DIR", REPO_ROOT / "data"))
SESSION_STORE = os.environ.get("TABIB_SESSION_STORE", "memory")
