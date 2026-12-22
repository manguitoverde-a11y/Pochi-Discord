"""🏠 Her new home: where things live, a token that never reaches the log, and a restart systemd understands."""
import logging
from pathlib import Path

import pytest

from pochi_discord.app import RESTART_CODE, Paths, Redact


def test_her_files_live_in_her_own_folder_and_she_knows_where_telegram_pochi_kept_hers():
    p = Paths(home=Path("/home/mango"))
    assert p.db == Path("/home/mango/.local/share/pochi-discord/pochi-discord.db")
    assert p.token == Path("/home/mango/.local/share/pochi-discord/secrets/discord.json")
    assert p.old_db == Path("/home/mango/.local/share/pochi/pochi.db")
    assert p.old_token == Path("/home/mango/.local/share/pochi/secrets/discord.json")


def test_the_token_never_reaches_the_log():
    record = logging.LogRecord("x", logging.INFO, "", 0, "login with %s failed", ("abc.def.ghi",), None)
    Redact(lambda: "abc.def.ghi").filter(record)
    assert "abc.def.ghi" not in record.getMessage() and "[token]" in record.getMessage()


def test_a_restart_exits_with_a_code_systemd_restarts_on():
    assert RESTART_CODE != 0


def test_everything_is_wired_up(tmp_path):
    pytest.importorskip("discord")
    from pochi_discord.app import build
    front = build(Paths(home=tmp_path), version="1.0.0", restart=lambda: None)
    for part in ("giveaways", "corner", "settings", "mod", "guard", "members", "lives", "boss"):
        assert getattr(front, part) is not None, part
    assert front.notify == front.boss.tell
