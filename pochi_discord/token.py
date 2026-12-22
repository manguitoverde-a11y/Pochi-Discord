"""🎮 Discord: the bot's token. A private file (only Pochi's user can read it), never in a log or the repo."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

def clean_token(text: str | None) -> str | None:
    """A pasted token without spaces, quotes or a 'Bot ' in front; None if it can't be one."""
    t = (text or "").strip().strip("\"'").strip()
    t = re.sub(r"^bot\s+", "", t, flags=re.I)
    return t if t and not re.search(r"\s", t) else None


class DiscordToken:
    def __init__(self, path: Path):
        self.path = Path(path)

    def get(self) -> str | None:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return None
        token = data.get("token") if isinstance(data, dict) else None
        return token or None

    def save(self, token: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(self.path.parent, 0o700)   # the secrets folder: only Pochi's user
        tmp = self.path.with_suffix(".tmp")
        tmp.unlink(missing_ok=True)
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # private from the first byte
        with os.fdopen(fd, "w") as f:
            json.dump({"token": token}, f)
        tmp.replace(self.path)

    def forget(self) -> None:
        self.path.unlink(missing_ok=True)
