"""👑 The boss runs Pochi from Discord: /update, /status, /restart and /invite answer only the bot's owner (the person
who made it on Discord's developer page), always privately. Pochi's alerts (a missing switch, a raid) arrive as
DMs."""
from __future__ import annotations

import logging
import time
from typing import Awaitable, Callable

from .updater import UpdateResult, update_reply

log = logging.getLogger(__name__)
NOT_BOSS = "👑 Only my owner can do that 💕"


def uptime(seconds: float) -> str:
    minutes = int(seconds // 60)
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    return f"{hours}h" if hours < 48 else f"{hours // 24}d"


class Boss:
    def __init__(self, update: Callable[[], Awaitable[UpdateResult]], restart: Callable[[], None], front,
                 dm: Callable[[int, str], Awaitable[None]], version: str,
                 clock: Callable[[], float] = time.time, started_at: float | None = None):
        self._update, self._restart, self.front, self._dm = update, restart, front, dm
        self.version, self.clock = version, clock
        self.started_at = started_at if started_at is not None else clock()
        self.owners: set[int] = set()
        self._pending: list[str] = []   # alerts from before she knew who her owner is

    async def set_owners(self, owners: set[int]) -> None:
        self.owners = set(owners)
        pending, self._pending = self._pending, []
        for text in pending:
            await self.tell(text)

    async def tell(self, text: str) -> None:
        """⚠️ A note for the boss, as a DM."""
        if not self.owners:
            self._pending = (self._pending + [text])[-10:]
            return
        for owner in sorted(self.owners):
            try:
                await self._dm(owner, text)
            except Exception:
                log.warning("Discord: couldn't DM the owner (DMs closed?)")

    def _is_boss(self, interaction) -> bool:
        return interaction.user.id in self.owners

    async def update(self, interaction) -> None:
        if not self._is_boss(interaction):
            await interaction.response.send_message(NOT_BOSS, ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        result = await self._update()
        await interaction.followup.send(update_reply(result), ephemeral=True)
        if result.restart:
            log.info("Restarting after /update")
            self._restart()

    async def status(self, interaction) -> None:
        if not self._is_boss(interaction):
            await interaction.response.send_message(NOT_BOSS, ephemeral=True)
            return
        text = (f"💕 Pochi {self.version}: {self.front.status()}.\n"
                f"⏱️ Up for {uptime(self.clock() - self.started_at)}.")
        await interaction.response.send_message(text, ephemeral=True)

    async def invite(self, interaction, link: str) -> None:
        if not self._is_boss(interaction):
            await interaction.response.send_message(NOT_BOSS, ephemeral=True)
            return
        await interaction.response.send_message(
            f"💌 **[Tap here to add me to a server]({link})**\n"
            "1. Pick the server (you need **Manage Server** there), leave everything ticked and tap **Authorize**.\n"
            "2. In that server: Server Settings → Roles, and drag my role above the people I should look after.\n"
            "3. Run /cornersetup and /modlog private there.", ephemeral=True)

    async def restart_cmd(self, interaction) -> None:
        if not self._is_boss(interaction):
            await interaction.response.send_message(NOT_BOSS, ephemeral=True)
            return
        await interaction.response.send_message("🔄 Restarting… back in ~15 s", ephemeral=True)
        log.info("Restarting (asked by the owner)")
        self._restart()
