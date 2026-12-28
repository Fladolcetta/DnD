"""Shared fixtures."""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch) -> Path:
    """Give every test its own empty database, away from the real one."""
    path = tmp_path / "data" / "dnd.sqlite3"
    monkeypatch.setenv("DND_DATABASE", str(path))
    return path
