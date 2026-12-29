"""Entry point for Vercel, which looks for `app` in this file. Elsewhere, run headroom.api:app."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import headroom.api

app = headroom.api.app
