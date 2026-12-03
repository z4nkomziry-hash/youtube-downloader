import sys
from pathlib import Path

# Make the repo root importable so `from app import app` works on Vercel.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app  # noqa: E402,F401
