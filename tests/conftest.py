"""Pytest configuration: load .env from project root so tests have access to env vars."""

from pathlib import Path

from dotenv import load_dotenv

# Project root is parent of tests/
_project_root = Path(__file__).resolve().parent.parent
load_dotenv(_project_root / ".env")
