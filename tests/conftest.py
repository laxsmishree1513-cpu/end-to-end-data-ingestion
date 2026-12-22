"""Isolated test storage; no test touches user or demo destination databases."""
import os, tempfile
from pathlib import Path

TEST_ROOT = Path(tempfile.mkdtemp(prefix="etl-studio-pytest-"))
os.environ["DATA_DIR"] = str(TEST_ROOT / "data")
os.environ["META_DATABASE_URL"] = f"sqlite:///{(TEST_ROOT / 'metadata.db').as_posix()}"
os.environ["ETL_SQLITE_URL"] = f"sqlite:///{(TEST_ROOT / 'destination.db').as_posix()}"
os.environ["JWT_SECRET"] = "pytest-only-secret-material-long-enough-0123456789abcdef"
os.environ["COOKIE_SECURE"] = "false"
os.environ["FRONTEND_ORIGINS"] = "http://localhost:5173"
