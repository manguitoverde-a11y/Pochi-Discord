"""👑 The boss runs Pochi from Discord now: /update, /status, /restart (only the bot's owner), and her alerts
arrive as DMs."""
import pytest

from pochi_discord.boss import Boss
from pochi_discord.updater import UpdateResult

pytestmark = pytest.mark.anyio
OWNER, FRIEND = 111, 222


class Response:
    def __init__(self, log):
        self.log = log

    async def send_message(self, text, ephemeral=False):
        self.log.append(("send", text, ephemeral))

    async def defer(self, ephemeral=False, thinking=False):
        self.log.append(("defer", ephemeral))


class Followup:
    def __init__(self, log):
        self.log = log

    async def send(self, text, ephemeral=False):
        self.log.append(("followup", text, ephemeral))


class Interaction:
    def __init__(self, user_id):
        self.log = []
        self.user = type("U", (), {"id": user_id})()
        self.response, self.followup = Response(self.log), Followup(self.log)


class Front:
    def status(self):
        return "online in 2 server(s)"


def boss(result=UpdateResult(True, commits=["🦆 corner fix"]), dms=None):
    restarts = []

    async def update():
        return result

    async def dm(user_id, text):
        dms.append((user_id, text)) if dms is not None else None

    b = Boss(update=update, restart=lambda: restarts.append(1), front=Front(), dm=dm, version="1.0.0",
             clock=lambda: 1000.0, started_at=1000.0 - 3 * 3600)
    b.owners = {OWNER}
    return b, restarts


async def test_only_the_owner_can_update():
    b, restarts = boss()
    i = Interaction(FRIEND)
    await b.update(i)
    assert i.log[0][0] == "send" and i.log[0][2] is True and not restarts


async def test_update_lists_the_changes_privately_and_restarts():
    b, restarts = boss()
    i = Interaction(OWNER)
    await b.update(i)
    assert i.log[0] == ("defer", True)
    kind, text, private = i.log[1]
    assert kind == "followup" and private and "corner fix" in text and "Restarting" in text
    assert restarts == [1]


async def test_nothing_new_means_no_restart():
    b, restarts = boss(UpdateResult(True))
    i = Interaction(OWNER)
    await b.update(i)
    assert "up to date" in i.log[1][1] and not restarts


async def test_a_failed_update_says_why_and_keeps_running():
    b, restarts = boss(UpdateResult(False, "Couldn't reach GitHub."))
    i = Interaction(OWNER)
    await b.update(i)
    assert "Couldn't reach GitHub" in i.log[1][1] and not restarts


async def test_status_shows_how_she_is_doing():
    b, _ = boss()
    i = Interaction(OWNER)
    await b.status(i)
    text = i.log[0][1]
    assert "online in 2 server(s)" in text and "1.0.0" in text and "3h" in text and i.log[0][2]


async def test_restart_is_for_the_owner_only():
    b, restarts = boss()
    await b.restart_cmd(Interaction(FRIEND))
    assert not restarts
    i = Interaction(OWNER)
    await b.restart_cmd(i)
    assert restarts == [1] and i.log[0][2]


async def test_alerts_reach_every_owner_by_dm():
    dms = []
    b, _ = boss(dms=dms)
    b.owners = {OWNER, 333}
    await b.tell("🎮 hi")
    assert sorted(dms) == [(OWNER, "🎮 hi"), (333, "🎮 hi")]


async def test_alerts_before_she_knows_her_owner_are_kept_for_later():
    dms = []
    b, _ = boss(dms=dms)
    b.owners = set()
    await b.tell("⚠️ early")
    assert dms == []
    await b.set_owners({OWNER})
    assert dms == [(OWNER, "⚠️ early")]


LINK = "https://discord.example/invite-pochi"


async def test_the_owner_gets_an_invite_link_privately_with_what_to_do_next():
    b, _ = boss()
    i = Interaction(OWNER)
    await b.invite(i, LINK)
    kind, text, private = i.log[0]
    assert private and f"({LINK})" in text and "Authorize" in text
    assert "Manage Server" in text and "drag my role" in text and "/cornersetup" in text


async def test_nobody_else_gets_the_invite_link():
    b, _ = boss()
    i = Interaction(FRIEND)
    await b.invite(i, LINK)
    assert LINK not in i.log[0][1] and i.log[0][2]
