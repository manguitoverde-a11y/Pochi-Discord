"""👑 The boss's slash commands (hidden from everyone but admins; Pochi also checks it's really her owner)."""
from __future__ import annotations

import discord
from discord import app_commands

ADMINS = discord.Permissions(administrator=True)
# What she needs, and nothing more. Discord only lets her give #the-corner permissions that she has herself.
INVITE = discord.Permissions(
    view_channel=True, send_messages=True, send_messages_in_threads=True, read_message_history=True,
    embed_links=True, add_reactions=True, mention_everyone=True,                             # links, giveaways, lives
    create_public_threads=True, create_private_threads=True, manage_threads=True,            # the corner
    manage_channels=True, manage_roles=True,
    manage_messages=True, kick_members=True, ban_members=True, moderate_members=True,        # moderation
    manage_guild=True)                                                                       # raid guard


def invite_link(app_id: int) -> str:
    return discord.utils.oauth_url(app_id, permissions=INVITE, scopes=("bot", "applications.commands"))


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

    @app_commands.command(name="invite", description="👑 Get a link to add Pochi to another server")
    @app_commands.default_permissions(administrator=True)
    async def invite(interaction: discord.Interaction) -> None:
        await boss.invite(interaction, invite_link(interaction.application_id))

    return [update, status, restart, invite]
