"""🎮 Discord: the bot token is kept like every other secret: private file, never in chat."""
import json
import stat

from pochi_discord.token import DiscordToken, clean_token


def test_saved_privately_and_forgotten_completely(tmp_path):
    t = DiscordToken(tmp_path / "secrets" / "discord.json")
    assert t.get() is None
    t.save("abc.def.ghi")
    assert t.get() == "abc.def.ghi"
    assert json.loads(t.path.read_text()) == {"token": "abc.def.ghi"}
    assert stat.S_IMODE(t.path.stat().st_mode) == 0o600
    t.forget()
    assert t.get() is None and not t.path.exists()


def test_a_broken_file_means_no_token(tmp_path):
    t = DiscordToken(tmp_path / "discord.json")
    t.path.write_text("not json")
    assert t.get() is None


def test_the_secrets_folder_is_private_too(tmp_path):
    t = DiscordToken(tmp_path / "secrets" / "discord.json")
    t.save("abc")
    assert stat.S_IMODE(t.path.parent.stat().st_mode) == 0o700


def test_a_pasted_token_is_cleaned_up():
    assert clean_token("  abc.def.ghi \n") == "abc.def.ghi"
    assert clean_token('"abc.def"') == "abc.def"
    assert clean_token("Bot abc.def") == "abc.def"
    assert clean_token("") is None and clean_token("two words") is None
