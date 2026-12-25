from urllib.parse import parse_qs, urlsplit

import pytest

discord = pytest.importorskip("discord")

from pochi_discord.boss_glue import INVITE, boss_commands, invite_link, owners_of   # noqa: E402
from pochi_discord.corner_glue import CORNERED, MOD, POCHI                       # noqa: E402


def test_the_boss_commands_are_hidden_from_everyone_but_admins():
    cmds = boss_commands(object())
    assert sorted(c.name for c in cmds) == ["invite", "restart", "status", "update"]
    assert all(c.default_permissions == discord.Permissions(administrator=True) for c in cmds)


def test_the_owner_is_the_bots_owner_or_its_team():
    solo = type("A", (), {"team": None, "owner": type("O", (), {"id": 5})()})()
    team = type("A", (), {"team": type("T", (), {"members": [type("M", (), {"id": 7})(),
                                                               type("M", (), {"id": 8})()]})(), "owner": None})()
    assert owners_of(solo) == {5} and owners_of(team) == {7, 8}


def test_the_invite_link_adds_her_with_her_commands_and_her_permissions():
    parts = urlsplit(str(invite_link(123)))
    q = parse_qs(parts.query)
    assert parts.hostname == "discord.com" and q["client_id"] == ["123"]
    assert set(q["scope"][0].split()) == {"bot", "applications.commands"}
    assert int(q["permissions"][0]) == INVITE.value


def test_she_asks_for_what_her_commands_need_and_never_for_administrator():
    need = discord.Permissions(kick_members=True, ban_members=True, moderate_members=True, manage_messages=True,
                               manage_guild=True, manage_roles=True, manage_channels=True, embed_links=True,
                               mention_everyone=True)   # the last one: pinging a role in live alerts
    assert INVITE.is_superset(need) and not INVITE.administrator


def test_the_corner_only_uses_permissions_the_invite_gives_her():
    """Discord refuses a channel with permissions the bot doesn't have itself."""
    names = set(CORNERED) | set(MOD) | set(POCHI)
    assert INVITE.is_superset(discord.Permissions(**{n: True for n in names}))


def test_the_corner_never_sets_manage_permissions_on_its_channel():
    """Discord lets only full administrators do that: without it, #the-corner couldn't be made."""
    for perms in (CORNERED, MOD, POCHI):
        assert not {"manage_permissions", "manage_roles"} & set(perms)
