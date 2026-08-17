import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))).expanduser().resolve()
DB_PATH = DATA_DIR / "pmo.db"

# Auto-approval is disabled by design — agents prepare, humans decide.
AUTO_APPROVE_ENABLED = False

# Illustrative score thresholds (not used for auto-approval).
HIGH_LIKELIHOOD_THRESHOLD = 87
LOW_LIKELIHOOD_THRESHOLD = 31
