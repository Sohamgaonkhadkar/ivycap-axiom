"""Vercel entry point for the same-origin Axiom API."""
import os

os.environ.setdefault("AXIOM_STORAGE", "vercel")
os.environ.setdefault("AXIOM_COOKIE_SECURE", "true")

from backend.axiom.main import app  # noqa: E402,F401
