"""📦 Moving in from Telegram Pochi (once): her Discord memories and the bot token. The old files are only read."""
from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

from .token import DiscordToken

DONE_KEY = "moved_in_from_pochi"
KEYS = {   # what each memory is, in plain words
    "discord_giveaways": "giveaways",
    "discord_corner": "the corner",
    "discord_warnings": "warnings",
    "discord_settings": "log channels and welcome",
    "discord_lives": "live alerts",
}


def _read_old(db: Path) -> dict[str, str]:
    if not Path(db).is_file():
        return {}
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as c:   # read-only: Telegram Pochi's file stays as it is
        try:
            rows = c.execute(f"SELECT key, value FROM kv WHERE key IN ({','.join('?' * len(KEYS))})",
                             tuple(KEYS)).fetchall()
        except sqlite3.DatabaseError:
            return {}
    return dict(rows)


async def import_from_pochi(old_db: Path, old_token: Path, store, token: DiscordToken) -> list[str]:
    """Copy what isn't here yet, once. Returns what came over, in plain words (never the token itself)."""
    if await store.kv_get(DONE_KEY):
        return []
    moved = []
    for key, value in (await asyncio.to_thread(_read_old, old_db)).items():
        if value and await store.kv_get(key) is None:
            await store.kv_set(key, value)
            moved.append(KEYS[key])
    old = DiscordToken(old_token).get()
    if old and not token.get():
        token.save(old)
        moved.append("the bot token")
    if moved or Path(old_db).is_file():
        await store.kv_set(DONE_KEY, "1")
    return moved
