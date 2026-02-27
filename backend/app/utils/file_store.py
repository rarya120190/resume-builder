"""
app/utils/file_store.py - In-Process File ID → Parsed Text Store

PURPOSE:
    A lightweight in-memory store (with optional disk persistence) that maps
    a generated file_id to the parsed text from an uploaded master resume.

    The user uploads their master resume ONCE. The parsed text is stored
    here and referenced by file_id in subsequent generation requests.

    For production at scale, replace this with Redis or a database table.

HOW IT FITS IN:
    Upload  → DocumentParser → FileStore.save(file_id, text)
    Generate → FileStore.get(file_id) → feeds text to AI prompt

EXTENDING:
    - Swap to Redis: replace the dict with a Redis client
    - Swap to DB: store in a `resumes` table via SQLAlchemy
"""

from __future__ import annotations

import uuid
from pathlib import Path


class FileStore:
    """
    Simple in-memory dictionary store for parsed resume text.
    Thread-safe for single-worker development use.
    For multi-worker production, use Redis instead.
    """

    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    def save(self, text: str) -> str:
        """
        Store parsed resume text and return a unique file_id.

        Args:
            text: Plain text content of the parsed resume.

        Returns:
            A UUID string that the frontend sends back on generation.
        """
        file_id = str(uuid.uuid4())
        self._store[file_id] = text
        return file_id

    def get(self, file_id: str) -> str | None:
        """Retrieve parsed resume text by file_id. Returns None if not found."""
        return self._store.get(file_id)

    def delete(self, file_id: str) -> None:
        """Remove a file_id entry (e.g. after generation is complete)."""
        self._store.pop(file_id, None)

    def exists(self, file_id: str) -> bool:
        return file_id in self._store


# Module-level singleton shared across the app
file_store = FileStore()
