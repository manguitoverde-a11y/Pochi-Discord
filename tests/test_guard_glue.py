"""🛡️ Scam guard and the edit/delete log with pretend messages (runs where discord.py is installed)."""
import pytest

discord = pytest.importorskip("discord")

from pochi_discord.corner import COMPROMISED          # noqa: E402
from pochi_discord.guard_glue import Guard, exempt    # noqa: E402
from pochi_discord.scam import SpamTracker            # noqa: E402

pytestmark = pytest.mark.anyio


class Perms:
    def __init__(self, admin=False, mod=False):
        self.administrator, self.manage_messages, self.moderate_members = admin, mod, mod


class Author:
    def __init__(self, aid=5, bot=False, admin=False, mod=False):
        self.id, self.bot, self.guild_permissions = aid, bot, Perms(admin, mod)


class Partial:
    def __init__(self, channel, mid):
        self.channel, self.mid = channel, mid

    async def delete(self):
        if self.channel.locked:
            raise discord.Forbidden(type("R", (), {"status": 403, "reason": "x"})(), "no")
        self.channel.deleted.append(self.mid)


class Channel:
    def __init__(self, cid):
        self.id, self.deleted, self.locked, self.messages = cid, [], False, {}

    def get_partial_message(self, mid):
        return Partial(self, mid)

    async def fetch_message(self, mid):
        return self.messages[mid]


class Guild:
    def __init__(self):
        self.chans = {c: Channel(c) for c in (100, 101, 102)}
        self.threads, self.members = {200: Channel(200)}, {}

    def get_channel(self, cid):   # like discord.py: never a thread
        return self.chans.get(cid)

    def get_channel_or_thread(self, cid):
        return self.chans.get(cid) or self.threads.get(cid)

    def get_member(self, uid):
        return self.members.get(uid)


class Message:
    def __init__(self, guild, channel, mid, text, author=None):
        self.guild, self.channel, self.id, self.content = guild, guild.get_channel_or_thread(channel), mid, text
        self.author = author or Author()
        self.attachments, self.jump_url = [], "https://discord.com/channels/1/2/3"


class Logger:
    def __init__(self):
        self.private_lines, self._quiet = [], set()

    def quiet(self, ids):
        self._quiet |= set(ids)

    def is_quiet(self, mid):
        return mid in self._quiet

    async def private(self, guild, text):
        self.private_lines.append(text)


class Corner:
    def __init__(self):
        self.put_calls = []

    async def put(self, guild, member, reason, mod_id, note=None):
        self.put_calls.append((member.id, mod_id, note))
        return None, None, None


def guard():
    return Guard(Logger(), Corner(), SpamTracker())


async def test_a_scam_link_is_deleted_and_the_account_goes_to_the_corner():
    g, gd = Guild(), guard()
    handled = await gd.on_message(Message(g, 100, 1, "free nitro https://dlscord-gift.com/x"))
    assert handled and g.chans[100].deleted == [1]
    assert gd.corner.put_calls == [(5, None, COMPROMISED)]
    assert "dlscord-gift[.]com" in gd.logger.private_lines[-1]


async def test_copy_paste_spam_in_three_channels_deletes_all_three():
    g, gd = Guild(), guard()
    text = "look https://unknown.example/x"
    assert not await gd.on_message(Message(g, 100, 1, text))
    assert not await gd.on_message(Message(g, 101, 2, text))
    assert await gd.on_message(Message(g, 102, 3, text))
    assert [g.chans[c].deleted for c in (100, 101, 102)] == [[1], [2], [3]]


@pytest.mark.parametrize("author", [Author(admin=True), Author(mod=True), Author(bot=True)])
async def test_admins_mods_and_bots_are_never_touched(author):
    g, gd = Guild(), guard()
    assert not await gd.on_message(Message(g, 100, 1, "https://dlscord-gift.com/x", author)) and exempt(author)


async def test_normal_messages_pass():
    g, gd = Guild(), guard()
    assert not await gd.on_message(Message(g, 100, 1, "https://www.tiktok.com/@a/video/1"))


async def test_deleted_and_edited_messages_go_to_the_private_log_but_not_pochis_own():
    g, gd = Guild(), guard()
    await gd.on_delete(Message(g, 100, 7, "i said something"))
    assert "i said something" in gd.logger.private_lines[-1] and "<@5>" in gd.logger.private_lines[-1]
    gd.logger.quiet([8])
    await gd.on_delete(Message(g, 100, 8, "scam"))
    assert len(gd.logger.private_lines) == 1
    await gd.on_edit(Message(g, 100, 9, "before"), Message(g, 100, 9, "after"))
    assert "before" in gd.logger.private_lines[-1] and "after" in gd.logger.private_lines[-1]


SCAM = "https://dlscord-gift.com/x"


async def test_a_scam_inside_a_thread_is_deleted():
    g, gd = Guild(), guard()
    assert await gd.on_message(Message(g, 200, 1, SCAM))
    assert g.threads[200].deleted == [1] and "1 message(s) deleted" in gd.logger.private_lines[-1]


async def test_the_log_says_when_a_scam_couldnt_be_deleted():
    g, gd = Guild(), guard()
    g.chans[100].locked = True
    assert await gd.on_message(Message(g, 100, 1, SCAM))
    line = gd.logger.private_lines[-1]
    assert "0 message(s) deleted" in line and "couldn't delete 1" in line and "Manage Messages" in line
    assert gd.corner.put_calls   # still off to the corner


async def test_editing_a_scam_into_a_message_is_caught():
    g, gd = Guild(), guard()
    await gd.on_edit(Message(g, 100, 9, "hi"), Message(g, 100, 9, SCAM))
    assert g.chans[100].deleted == [9] and gd.corner.put_calls == [(5, None, COMPROMISED)]


async def test_a_mod_editing_in_a_link_is_left_alone():
    g, gd, mod = Guild(), guard(), Author(mod=True)
    await gd.on_edit(Message(g, 100, 9, "hi", mod), Message(g, 100, 9, SCAM, mod))
    assert g.chans[100].deleted == [] and gd.corner.put_calls == []


@pytest.mark.parametrize("author,gone", [(Author(), [9]), (Author(mod=True), [])])
async def test_editing_a_scam_into_a_message_she_forgot_is_caught_too(author, gone):
    """Sent before a restart: Discord only says which message, so she looks up the message and its author."""
    g, gd = Guild(), guard()
    g.members[5] = author
    g.chans[100].messages[9] = Message(g, 100, 9, SCAM, type("User", (), {"id": 5, "bot": False})())
    await gd.on_forgotten_edit(g, 100, 9, SCAM)
    assert g.chans[100].deleted == gone


async def test_a_normal_edit_of_a_forgotten_message_isnt_looked_up():
    g, gd = Guild(), guard()
    await gd.on_forgotten_edit(g, 100, 9, "fixed a typo")   # looking it up would fail: she doesn't have it
    assert gd.logger.private_lines == []
