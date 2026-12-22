"""📦 Moving in: her Discord memories (giveaways, the corner, warnings, log channels, live alerts) and her token
come over from Telegram Pochi once. The old files are only read, never changed."""
import json
import sqlite3

import pytest

from pochi_discord.importer import KEYS, import_from_pochi
from pochi_discord.kv import Store
from pochi_discord.token import DiscordToken

pytestmark = pytest.mark.anyio


def old_pochi(tmp_path, token="old.tok.en"):
    db = tmp_path / "pochi" / "pochi.db"
    db.parent.mkdir()
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT)")
        c.execute("INSERT INTO kv VALUES ('discord_giveaways', '{\"g1\": {}}')")
        c.execute("INSERT INTO kv VALUES ('discord_warnings', '{\"9\": []}')")
        c.execute("INSERT INTO kv VALUES ('language', 'es')")   # Telegram's own: stays there
    secret = tmp_path / "pochi" / "secrets" / "discord.json"
    if token:
        secret.parent.mkdir()
        secret.write_text(json.dumps({"token": token}))
    return db, secret


async def test_her_discord_memories_and_token_move_in(tmp_path):
    db, secret = old_pochi(tmp_path)
    store, token = Store(tmp_path / "new" / "pd.db"), DiscordToken(tmp_path / "new" / "secrets" / "discord.json")
    got = await import_from_pochi(db, secret, store, token)
    assert await store.kv_get("discord_giveaways") == '{"g1": {}}'
    assert await store.kv_get("discord_warnings") == '{"9": []}'
    assert await store.kv_get("language") is None
    assert token.get() == "old.tok.en"
    assert "giveaways" in " ".join(got) and "token" in " ".join(got)
    assert "old.tok.en" not in " ".join(got)                                # never shown


async def test_moving_in_twice_never_overwrites_newer_things(tmp_path):
    db, secret = old_pochi(tmp_path)
    store, token = Store(tmp_path / "pd.db"), DiscordToken(tmp_path / "s" / "discord.json")
    await store.kv_set("discord_giveaways", '{"new": {}}')
    token.save("new.token")
    await import_from_pochi(db, secret, store, token)
    assert await store.kv_get("discord_giveaways") == '{"new": {}}' and token.get() == "new.token"


async def test_no_old_pochi_is_fine(tmp_path):
    store, token = Store(tmp_path / "pd.db"), DiscordToken(tmp_path / "s" / "discord.json")
    assert await import_from_pochi(tmp_path / "none.db", tmp_path / "none.json", store, token) == []


async def test_the_old_database_is_left_untouched(tmp_path):
    db, secret = old_pochi(tmp_path, token=None)
    before = db.read_bytes()
    await import_from_pochi(db, secret, Store(tmp_path / "pd.db"), DiscordToken(tmp_path / "s" / "d.json"))
    assert db.read_bytes() == before


def test_every_discord_memory_is_covered():
    assert set(KEYS) == {"discord_giveaways", "discord_corner", "discord_warnings", "discord_settings",
                         "discord_lives"}


async def test_she_moves_in_only_once(tmp_path):
    """Something cleared later (a finished giveaway list) never comes back from the old file."""
    db, secret = old_pochi(tmp_path)
    store, token = Store(tmp_path / "pd.db"), DiscordToken(tmp_path / "s" / "discord.json")
    await import_from_pochi(db, secret, store, token)
    await store.kv_set("discord_giveaways", None)
    assert await import_from_pochi(db, secret, store, token) == []
    assert await store.kv_get("discord_giveaways") is None
