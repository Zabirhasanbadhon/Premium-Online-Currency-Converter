"""Persistent response cache backed by the exchange_rate_cache table."""
from __future__ import annotations

import json
import time
from typing import Any, Optional

from database.database import Database, DatabaseError


class ApiCache:
    def __init__(self, db: Database):
        self.db = db

    def get(self, key: str, max_age: Optional[float] = None):
        """Return (payload, fetched_at) or None. max_age=None accepts stale entries."""
        try:
            row = self.db.cache_get(key)
        except DatabaseError:
            return None
        if not row:
            return None
        payload, fetched_at = row
        if max_age is not None and time.time() - fetched_at > max_age:
            return None
        try:
            return json.loads(payload), fetched_at
        except ValueError:
            return None

    def set(self, key: str, payload: Any) -> None:
        try:
            self.db.cache_set(key, json.dumps(payload))
        except DatabaseError:
            pass  # caching is best-effort

    def info(self) -> dict:
        try:
            return self.db.cache_info()
        except DatabaseError:
            return {"entries": 0, "bytes": 0, "last": None}

    def clear(self) -> None:
        self.db.cache_clear()
