"""Shared fixtures for the publication tests of the real books."""
from __future__ import annotations

from pathlib import Path

from tools.books import PublicationConfig, publication_config

REPO = Path(__file__).resolve().parents[2]


def python_concepts_config() -> PublicationConfig:
    return publication_config(REPO, 'python-concepts')
