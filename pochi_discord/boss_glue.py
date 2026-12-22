"""👑 The boss's slash commands (hidden from everyone but admins; Pochi also checks it's really her owner)."""
from __future__ import annotations

import discord
from discord import app_commands

ADMINS = discord.Permissions(administrator=True)


def owners_of(app_info) -> set[int]:
    """Who owns the bot on Discord's developer page: one person, or everyone on its team."""
    team = getattr(app_info, "team", None)
    if team is not None:
        return {m.id for m in team.members}
    owner = getattr(app_info, "owner", None)
    return {owner.id} if owner is not None else set()


def boss_commands(boss) -> list:
    @app_commands.command(name="update", description="👑 Get Pochi's newest version from GitHub")
    @app_commands.default_permissions(administrator=True)
    async def update(interaction: discord.Interaction) -> None:
        await boss.update(interaction)

    @app_commands.command(name="status", description="👑 How Pochi is doing")
    @app_commands.default_permissions(administrator=True)
    async def status(interaction: discord.Interaction) -> None:
        await boss.status(interaction)

    @app_commands.command(name="restart", description="👑 Restart Pochi (after turning on a switch)")
    @app_commands.default_permissions(administrator=True)
    async def restart(interaction: discord.Interaction) -> None:
        await boss.restart_cmd(interaction)

    return [update, status, restart]
