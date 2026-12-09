"""Vercel serverless entry point for the FastAPI app."""

import os
import sys

# Pastikan direktori backend (tempat package app/ berada) ada di sys.path
# agar `from app.main import app` dapat ditemukan oleh Vercel Python runtime
# yang mungkin berjalan dengan working directory root repository.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app

handler = app
