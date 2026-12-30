"""Shared fixtures."""

lazy from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch) -> Path:
    """Give every test its own empty database, away from the real one."""
    path = tmp_path / "data" / "dnd.sqlite3"
    monkeypatch.setenv("DND_DATABASE", str(path))
    return path


@pytest.fixture(autouse=True)
def sheet_pdf(tmp_path, monkeypatch) -> Path:
    """Point the app at a sheet that isn't there, whether or not the official one was downloaded."""
    path = tmp_path / "sheet.pdf"
    monkeypatch.setattr("dnd.sheet_pdf.SHEET_PDF", path)
    return path
