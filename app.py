"""Native Vercel FastAPI entrypoint for the existing ChurnIQ application."""
from pathlib import Path
import sys

APP_DIRECTORY = Path(__file__).resolve().parent / "customer churn"
if str(APP_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(APP_DIRECTORY))

from main import app  # noqa: E402,F401
