import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


import pytest


@pytest.fixture(autouse=True)
def temporary_history(tmp_path, monkeypatch):
    """Give every test an empty history so the real one is never touched."""
    from app import history
    monkeypatch.setattr(history, "path", tmp_path / "history.sqlite3")
    return history
