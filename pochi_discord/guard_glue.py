"""🛡️ Discord scam guard and the private edit/delete log (discord.py side)."""
from __future__ import annotations

import contextlib
import logging

import discord

from .corner import COMPROMISED
from .scam import SpamTracker, check

log = logging.getLogger(__name__)
QUOTE_MAX = 800


def _quote(text: str) -> str:
    text = (text or "").strip() or "(no text)"
    if len(text) > QUOTE_MAX:
        text = text[:QUOTE_MAX] + "…"
    return "\n".join("> " + line for line in text.splitlines())


def exempt(member) -> bool:
    """Bots, admins and moderators are never treated as scammers."""
    perms = getattr(member, "guild_permissions", None)
    return bool(getattr(member, "bot", False) or perms is None or perms.administrator or perms.manage_messages
                or perms.moderate_members)


class Guard:
    def __init__(self, logger, corner, tracker: SpamTracker | None = None):
        self.logger, self.corner = logger, corner
        self.tracker = tracker or SpamTracker()

    async def on_message(self, message) -> bool:
        """True when the message was a scam (deleted, author sent to the corner): nothing else should run."""
        guild = message.guild
        if guild is None or exempt(message.author):
            return False
        text = message.content or ""
        reason = check(text)
        spam = self.tracker.add(message.author.id, message.channel.id, message.id, text)
        if reason is None and not spam:
            return False
        targets = set(self.tracker.copies(message.author.id, text)) | set(spam)
        targets.add((message.channel.id, message.id))
        await self._clean_up(guild, message.author, reason or "the same link in several channels at once", targets)
        return True

    async def _clean_up(self, guild, author, reason: str, targets: set) -> None:
        """Delete the scam and its copies, and send the hacked account to the corner."""
        self.logger.quiet(m for _, m in targets)
        gone = 0
        for channel_id, message_id in targets:
            channel = guild.get_channel_or_thread(channel_id)
            if channel is None:
                continue
            try:
                await channel.get_partial_message(message_id).delete()
                gone += 1
            except discord.NotFound:
                gone += 1   # already deleted
            except discord.HTTPException:
                pass
        log.info("Discord: scam guard deleted %d of %d message(s)", gone, len(targets))
        problem = None
        if self.corner is not None:
            problem, _, _ = await self.corner.put(guild, author, "Looks like a compromised account "
                                                  "(scam links)", None, note=COMPROMISED)
        line = f"🛡️ Scam guard: {reason} · {gone} message(s) deleted"
        if gone < len(targets):
            line += f" · couldn't delete {len(targets) - gone} (do I have Manage Messages there?)"
        if problem:
            line += f" · couldn't send them to the corner: {problem}"
        await self.logger.private(guild, f"{line}\n-# <@{author.id}>")

    async def on_delete(self, message) -> None:
        """From Discord's memory of recent messages: what a deleted message said (private log only)."""
        if message is None or message.guild is None or getattr(message.author, "bot", True):
            return
        if self.logger.is_quiet(message.id):
            return   # Pochi deleted it herself (scam, purge): already logged
        files = f"\n📎 {len(message.attachments)} file(s)" if message.attachments else ""
        await self.logger.private(message.guild, f"🗑️ <@{message.author.id}>'s message was deleted in "
                                                 f"<#{message.channel.id}>:\n{_quote(message.content)}{files}")

    async def on_edit(self, before, after) -> None:
        if after.guild is None or getattr(after.author, "bot", True) or before.content == after.content:
            return
        await self.logger.private(after.guild, f"✏️ <@{after.author.id}> edited a message in <#{after.channel.id}> "
                                               f"({after.jump_url}):\n**Before:**\n{_quote(before.content)}\n"
                                               f"**After:**\n{_quote(after.content)}")
        await self._check_edit(after.guild, after.author, after.channel.id, after.id, after.content)

    async def on_forgotten_edit(self, guild, channel_id: int, message_id: int, text: str) -> None:
        """An edit of a message she no longer remembers (from before a restart). Discord only says which one, so
        she looks up who wrote it, and only when the new text is a scam."""
        channel = guild.get_channel_or_thread(channel_id) if guild is not None and check(text) else None
        if channel is None:
            return
        with contextlib.suppress(discord.HTTPException):   # deleted meanwhile, or they left the server
            user = (await channel.fetch_message(message_id)).author
            member = guild.get_member(user.id) or await guild.fetch_member(user.id)
            await self._check_edit(guild, member, channel_id, message_id, text)

    async def _check_edit(self, guild, author, channel_id: int, message_id: int, text: str) -> None:
        """A harmless message edited into a scam later."""
        reason = None if exempt(author) else check(text or "")
        if reason:
            await self._clean_up(guild, author, f"{reason} (edited in)", {(channel_id, message_id)})
