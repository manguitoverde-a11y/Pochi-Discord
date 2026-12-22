"""💾 Pochi's notebook on Discord: one small SQLite file of keys and values (giveaways, the corner, warnings,
log channels, live alerts). Each read and write runs in a thread, so Discord never waits on the disk."""
from __future__ import annotations

import asyncio
import os
import sqlite3
from pathlib import Path


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        with self._connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT)")
        os.chmod(self.path, 0o600)   # only Pochi's user can read it

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def _get(self, key: str) -> str | None:
        with self._connect() as c:
            row = c.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def _set(self, key: str, value: str | None) -> None:
        with self._connect() as c:
            if value is None:
                c.execute("DELETE FROM kv WHERE key=?", (key,))
            else:
                c.execute("INSERT OR REPLACE INTO kv VALUES (?,?)", (key, value))

    async def kv_get(self, key: str) -> str | None:
        async with self._lock:
            return await asyncio.to_thread(self._get, key)

    async def kv_set(self, key: str, value: str | None) -> None:
        async with self._lock:
            await asyncio.to_thread(self._set, key, value)
