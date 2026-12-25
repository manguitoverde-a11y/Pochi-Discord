"""🏠 Her new home: where things live, a token that never reaches the log, and a restart systemd understands."""
import logging
from pathlib import Path

import pytest

from pochi_discord.app import RESTART_CODE, Paths, PrivateFormatter


def test_her_files_live_in_her_own_folder_and_she_knows_where_telegram_pochi_kept_hers():
    p = Paths(home=Path("/home/mango"))
    assert p.db == Path("/home/mango/.local/share/pochi-discord/pochi-discord.db")
    assert p.token == Path("/home/mango/.local/share/pochi-discord/secrets/discord.json")
    assert p.old_db == Path("/home/mango/.local/share/pochi/pochi.db")
    assert p.old_token == Path("/home/mango/.local/share/pochi/secrets/discord.json")


def test_the_token_never_reaches_the_log():
    assert logged("login with %s failed", "abc.def.ghi") == "INFO login with [token] failed"


def logged(msg, *args, exc=None):
    record = logging.LogRecord("x", logging.INFO, "", 0, msg, args, exc)
    return PrivateFormatter("abc.def.ghi").format(record)


def test_links_and_ids_never_reach_the_log():
    """discord.py's own 'slow down' warning carries the full address, with server and user IDs in it."""
    text = logged("We are being rate limited. %s %s responded with 429. Retrying in %.2f seconds.", "PUT",
                  "https://discord.com/api/v10/guilds/111111111111111111/members/222222222222222222", 1.5)
    assert text == "INFO We are being rate limited. PUT [link] responded with 429. Retrying in 1.50 seconds."
    assert logged("chunks for guild_id %s.", 111111111111111111) == "INFO chunks for guild_id [id]."


def test_error_details_are_private_too():
    try:
        raise RuntimeError("https://x.example/a abc.def.ghi 222222222222222222")
    except RuntimeError as e:
        text = logged("Oops", exc=(type(e), e, e.__traceback__))
    assert "Traceback" in text and "RuntimeError: [link] [token] [id]" in text


def test_pochis_own_lines_stay_readable():
    line = "Discord: giveaway drawn, 1 winner(s) from 2500 entries"
    assert logged(line) == f"INFO {line}"


def test_the_running_bot_logs_through_the_private_format(tmp_path, capsys):
    from pochi_discord.app import setup_logging
    from pochi_discord.token import DiscordToken
    root = logging.getLogger()
    before, level = root.handlers[:], root.level
    try:
        setup_logging(DiscordToken(tmp_path / "t.json"))
        logging.getLogger("discord.http").warning("PUT https://discord.com/x/222222222222222222")
    finally:
        root.handlers[:] = before
        root.setLevel(level)
    assert capsys.readouterr().out == "WARNING PUT [link]\n"


def test_a_restart_exits_with_a_code_systemd_restarts_on():
    assert RESTART_CODE != 0


def test_everything_is_wired_up(tmp_path):
    pytest.importorskip("discord")
    from pochi_discord.app import build
    front = build(Paths(home=tmp_path), version="1.0.0", restart=lambda: None)
    for part in ("giveaways", "corner", "settings", "mod", "guard", "members", "lives", "boss"):
        assert getattr(front, part) is not None, part
    assert front.notify == front.boss.tell
