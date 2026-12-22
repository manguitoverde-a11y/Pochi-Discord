import pytest

discord = pytest.importorskip("discord")

from pochi_discord.boss_glue import boss_commands, owners_of   # noqa: E402


def test_the_boss_commands_are_hidden_from_everyone_but_admins():
    cmds = boss_commands(object())
    assert sorted(c.name for c in cmds) == ["restart", "status", "update"]
    assert all(c.default_permissions == discord.Permissions(administrator=True) for c in cmds)


def test_the_owner_is_the_bots_owner_or_its_team():
    solo = type("A", (), {"team": None, "owner": type("O", (), {"id": 5})()})()
    team = type("A", (), {"team": type("T", (), {"members": [type("M", (), {"id": 7})(),
                                                               type("M", (), {"id": 8})()]})(), "owner": None})()
    assert owners_of(solo) == {5} and owners_of(team) == {7, 8}
