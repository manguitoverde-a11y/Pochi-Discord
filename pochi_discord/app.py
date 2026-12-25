"""🏠 Pochi's home on Discord: wires everything together and runs until told to stop or restart.

    python -m pochi_discord          run her (systemd does this)
    python -m pochi_discord token    save the bot token (asked privately, never shown)
"""
from __future__ import annotations

import asyncio
import getpass
import logging
import re
import signal
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__
from .importer import import_from_pochi
from .kv import Store
from .token import DiscordToken, clean_token

log = logging.getLogger("pochi_discord")
RESTART_CODE = 75   # non-zero, so the service's Restart=on-failure starts the new version
REPO = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Paths:
    home: Path = field(default_factory=Path.home)

    @property
    def data(self) -> Path:
        return self.home / ".local/share/pochi-discord"

    @property
    def db(self) -> Path:
        return self.data / "pochi-discord.db"

    @property
    def token(self) -> Path:
        return self.data / "secrets" / "discord.json"

    @property
    def old_db(self) -> Path:   # Telegram Pochi's, read once when she moves in
        return self.home / ".local/share/pochi/pochi.db"

    @property
    def old_token(self) -> Path:
        return self.home / ".local/share/pochi/secrets/discord.json"


class PrivateFormatter(logging.Formatter):
    """The token, links and Discord IDs never reach the log, whatever prints them (discord.py and error details
    included)."""
    LINK = re.compile(r"\b(?:https?|wss?)://\S+", re.I)
    ID = re.compile(r"\b\d{15,20}\b")

    def __init__(self, token: str | None):
        super().__init__("%(levelname)s %(message)s")
        self.token = token

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        if self.token:
            text = text.replace(self.token, "[token]")
        return self.ID.sub("[id]", self.LINK.sub("[link]", text))


def setup_logging(token: DiscordToken) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(PrivateFormatter(token.get()))   # read once: a new token means a restart anyway
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)


def version() -> str:
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True,
                                text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = ""
    return f"{__version__} ({commit})" if commit else __version__


def build(paths: Paths, version: str, restart):
    """Every part of Pochi on Discord, ready to go online."""
    from .boss import Boss
    from .client import DiscordFront
    from .corner import CornerStore
    from .corner_glue import Corner
    from .giveaway_glue import Giveaways
    from .giveaways import GiveawayStore
    from .guard_glue import Guard
    from .lives import LiveStore
    from .lives_glue import Lives
    from .members_glue import Members
    from .mod_glue import Moderation
    from .moderation import WarnStore
    from .modlog import SettingsStore
    from .modlog_glue import Logger
    from .probe import Health
    from .runner import SubprocessRunner
    from .updater import self_update
    from .watcher import Watcher
    from .web import HttpClient, ensure_public

    db = Store(paths.db)
    runner = SubprocessRunner()
    watcher = Watcher(HttpClient(), Health(), check=ensure_public)
    settings = SettingsStore(db)
    logger = Logger(settings)
    corner = Corner(CornerStore(db), logger=logger)
    front = DiscordFront(DiscordToken(paths.token), watcher, notify=None,
                         giveaways=Giveaways(GiveawayStore(db)), corner=corner, settings=settings,
                         mod=Moderation(WarnStore(db), logger, corner=corner), guard=Guard(logger, corner),
                         members=Members(settings, logger, corner=corner), lives=Lives(LiveStore(db), runner))

    async def dm(user_id: int, text: str) -> None:
        if front.client is None:
            raise RuntimeError("not connected")
        await front.client.dm(user_id, text)

    front.boss = Boss(update=lambda: self_update(runner, REPO, Path(sys.executable)), restart=restart,
                      front=front, dm=dm, version=version)
    front.notify = front.boss.tell
    return front


async def serve(paths: Paths) -> int:
    token = DiscordToken(paths.token)
    moved = await import_from_pochi(paths.old_db, paths.old_token, Store(paths.db), token)
    setup_logging(token)
    if moved:
        log.info("Moved in from Telegram Pochi: %s", ", ".join(moved))
    if not token.get():
        log.warning("No bot token yet. On the Pi run: ~/pochi-discord/.venv/bin/python -m pochi_discord token")
        return 0
    done = asyncio.Event()
    code = {"value": 0}

    def restart() -> None:
        code["value"] = RESTART_CODE
        done.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, done.set)
        except (NotImplementedError, RuntimeError):
            pass
    front = build(paths, version(), restart)
    log.info("Pochi %s starting", front.boss.version)
    await front.start()
    await done.wait()
    await front.stop()
    log.info("Stopped")
    return code["value"]


def save_token(paths: Paths) -> int:
    print("Paste the bot token from Discord's Bot tab (it won't show while you paste), then press Enter:")
    token = clean_token(getpass.getpass(""))
    if not token:
        print("That doesn't look like a token. Nothing was saved.")
        return 1
    DiscordToken(paths.token).save(token)
    print("Saved privately. Now run: systemctl --user restart pochi-discord")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    paths = Paths()
    if argv[:1] == ["token"]:
        return save_token(paths)
    return asyncio.run(serve(paths))
