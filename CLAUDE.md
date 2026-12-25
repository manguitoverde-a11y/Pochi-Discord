# Pochi on Discord 🎮💕: notes for coding sessions

Pochi's home on Discord. She **fixes broken link previews (never downloads anything)**, runs giveaways, and helps
moderators with a time-out corner, anonymous public logs, and scam and raid guards. She also welcomes members
and posts 🔴 live alerts. She runs on the boss's **Raspberry Pi 5** as the systemd **user** service
`pochi-discord`.

She's the sister of the Telegram bot **[Pochi](https://github.com/manguitoverde-a11y/Pochi)** (same name and
heart, separate repo and service). The two share no code and no process: trouble on one side never touches the
other. In December 2026 this code moved out of the Telegram repo. `importer.py` brought her memories over once.

The boss is not a programmer: he tests on Discord from his phone and reports back with screenshots and pastes.

---

## 🔒 Hard rules

**This repository is public.**

- **No real data, ever.** No real Discord IDs, server or channel names, usernames, invite links or tokens in
  code, tests, docs or commits. Tests use made-up servers, people and links.
- **The token is secret.** Kept in `~/.local/share/pochi-discord/secrets/discord.json` (file `600`, folder
  `700`, `token.py`), saved with `python -m pochi_discord token` (asked privately, never echoed). Never
  print it, never put it in a message.
- **No token, links or IDs in the log.** `PrivateFormatter` (`app.py`) hides them in every line, discord.py's and
  error details included. Log lines are plain ASCII.
- **Public mod logs never name the moderator** (`tests/test_modlog.py`). The private log has the details.
- **Never download media.** She only reads a page to find a working preview (`fixers.py`, `probe.py`).
- **Never open home or private network addresses** (`web.ensure_public`).
- **No force-push or history rewrite** without the boss's explicit OK.

---

## 🧪 How work is done here

1. **Test first**: failing test, watch it fail, implement, watch it pass.
2. **Whole suite green before every commit**:
   ```bash
   python3 -m pytest -q >/tmp/t.log 2>&1; rc=$?; tail -1 /tmp/t.log; echo rc=$rc
   ```
3. **Commit to `main`**, short emoji titles, ending with `Co-Authored-By: Claude <noreply@anthropic.com>`.
4. **Push and check CI** (GitHub Actions, Python 3.11 and 3.13, both must pass).
5. **The boss updates from Discord** with `/update`: fast-forward pull of `main`, refresh streamlink, restart.

**Local quirks**
- `discord.py` is usually not installed locally: tests that need it use `pytest.importorskip("discord")` and
  run in CI (the `*_glue.py` tests, `test_boss_glue.py`, the wiring test in `test_app.py`). Keep logic in
  plain modules (`giveaways.py`, `corner.py`, `moderation.py`, `boss.py`…) with plain tests, and keep the
  `*_glue.py` files thin.
- Async tests use `anyio` (`pytestmark = pytest.mark.anyio`, backend in `tests/conftest.py`).

**Talking to the boss**: dummy proof, short, what changed for him. Lay out the design and get his OK before
building something non-trivial.

---

## 🗺️ Where things are

| File | What it does |
|---|---|
| `app.py` | Paths, startup, wiring (`build()`), `token` command, restart exit code 75 |
| `client.py` | `DiscordFront` and the discord.py client: intents, reconnects, slash command registration, DMs |
| `boss.py` / `boss_glue.py` | 👑 `/update` `/status` `/restart` `/invite`: only the bot's owner (or its team), replies private |
| `watcher.py`, `fixers.py`, `probe.py` | 🔗 link preview fixer: which links, the fixed address, checking it works first |
| `giveaways.py` / `giveaway_glue.py` | 🎉 giveaways (fair draw, rules, rerolls, survive restarts) |
| `corner.py` / `corner_glue.py` | 🦆 the corner: time-out in a private animal thread, roles saved and given back |
| `moderation.py` / `mod_glue.py` | 🛠️ kick, ban, timeout, untimeout, warn, warnings, purge (3rd warning sends to the corner) |
| `modlog.py` / `modlog_glue.py` | 📋 public (anonymous) and private logs, edit/delete log, per-server settings |
| `scam.py` / `guard_glue.py` | 🛡️ scam guard, 🚨 raid guard (10 joins a minute pauses invites) |
| `members.py` / `members_glue.py` | 👋 welcome messages, member events |
| `lives.py` / `lives_glue.py` | 🔴 live alerts for TikTok, Twitch, Kick (streamlink) |
| `kv.py` | Her notebook: one SQLite key/value file (`~/.local/share/pochi-discord/pochi-discord.db`) |
| `importer.py` | One-time move-in from Telegram Pochi (only reads its files) |
| `updater.py`, `runner.py`, `web.py`, `errors.py` | `/update`, running programs with time limits, web requests, errors |
| `deploy/pochi-discord.service`, `install.sh` | The service and the one-command installer (safe to re-run) |

Stored memories (kv keys): `discord_giveaways`, `discord_corner`, `discord_warnings`, `discord_settings`,
`discord_lives`. Changing their shape needs a migration that reads the old shape.

---

## 💬 Her voice

- Pochi: sweet and flirty, never sexual or bratty. Never 😳 or 💋. Owner-only replies can be plain and short.
- Owner alerts go to the owner as **DMs** (`Boss.tell`), kept until she knows who the owner is.
- Slash commands moderators use should explain themselves in one line. Errors say what to do next.

---

## ⚠️ Gotchas

- **Intents**: Message Content and Server Members must be on (Discord developer page → Bot). Without Message
  Content she retries every few minutes. Without Server Members she runs without member features and asks for
  `/restart` once it's on.
- **Slash commands** can take a minute to show up after a restart.
- **Two bots on one token** answer everything twice: Telegram Pochi must never run Discord again.
