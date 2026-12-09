"""Vercel serverless entry point for the FastAPI app."""

import os
import sys

# Pastikan direktori backend (tempat package app/ berada) ada di sys.path
# agar `from app.main import app` dapat ditemukan oleh Vercel Python runtime
# yang berjalan dengan working directory root repository.
_backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from app.main import app

handler = app
