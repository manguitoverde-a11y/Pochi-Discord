# Pochi on Discord 🎮💕

Pochi's home on Discord. She keeps a server tidy and fun without ever downloading anything: she fixes broken link
previews, runs giveaways, and helps moderators with a time-out corner, anonymous public logs and guards against
scams and raids.

She is the Discord sister of [Pochi](https://github.com/manguitoverde-a11y/Pochi), the private Telegram bot. Same
name, same heart, separate homes: trouble on one side never touches the other.

## What she does

| | |
|---|---|
| 🔗 **Link previews** | TikTok, Instagram, X, Reddit and more get a working preview, tested before she posts it. The broken one is hidden. No pings |
| 🎉 **Giveaways** | `/giveaway start` · `end` · `reroll` · `cancel`, with rules (a role, a minimum account age) and a fair draw. They survive a restart |
| 🦆 **The corner** | `/corner` · `/release` · `/cornermods` · `/cornersetup`: a private animal thread per person, their roles saved and given back |
| 🛠️ **Moderation** | `/kick` `/ban` `/timeout` `/untimeout` `/warn` `/warnings` `/purge`. Every 3rd warning sends someone to the corner |
| 📋 **Logs** | `/modlog public` never names the moderator; `/modlog private` has every detail, plus an edit/delete log |
| 🛡️ **Scam guard** | Fake gift sites, bait and copy-paste spam are deleted on sight, and the hacked account goes to the corner |
| 🚨 **Raid guard** | 10 joins in a minute pauses invites; `/raid off` opens them again |
| 👋 **Welcome** | `/welcome set` · `off` |
| 🔴 **Live alerts** | `/livealerts add` · `remove` · `list` for TikTok, Twitch and Kick |

## Looking after her

The bot's owner (whoever made it on Discord's developer page) runs her from Discord. These commands answer only
the owner, always privately:

| Command | What it does |
|---|---|
| `/status` | How she's doing and for how long |
| `/update` | Gets her newest version from GitHub and restarts if something changed |
| `/restart` | After turning on a switch on Discord's Bot tab |
| `/invite` | A link to add her to another server, with the right permissions already ticked |

Her alerts (a missing switch, for example) arrive as DMs to the owner.

## Set up your own

1. On [Discord's developer page](https://discord.com/developers/applications): **New Application** → **Bot** →
   **Reset Token** (copy it). On the same tab turn on **Message Content Intent** and **Server Members Intent**, then
   **Save Changes**.
2. **OAuth2 → URL Generator** (only for her first server; after that, use `/invite`): tick `bot` and
   `applications.commands`, then the permissions she needs: View Channels, Send Messages, Send Messages in Threads,
   Read Message History, Embed Links, Add Reactions, Mention Everyone (to ping a role in live alerts), Create Public
   Threads, Create Private Threads, Manage Threads, Manage Channels, Manage Roles, Manage Messages, Kick Members, Ban
   Members, Timeout Members, and Manage Server (raid guard). Open the link and add her to your server.
3. On the Raspberry Pi, as a normal user:

   ```bash
   curl -sSL https://raw.githubusercontent.com/manguitoverde-a11y/Pochi-Discord/main/install.sh | bash
   ```

   It asks for the token (it won't show while you paste) and does the rest. Running it again is safe.

**Moving from Telegram Pochi?** The installer finds what she kept on the same Pi (giveaways, the corner,
warnings, log channels, live alerts and the token) and brings it over once. Telegram Pochi's files are only read.

Her log: `journalctl --user -u pochi-discord -f`

## Privacy

- **No downloads, no history.** She reads links only to find a working preview. Links, user IDs and the token
  never reach her log.
- **The token is private.** Kept in a file only the Pi's user can read, never in this repository.
- **Safe links only.** Addresses on home or private networks are never opened.
- **This repository holds no personal data.** Tests use invented people and links.

## How she is built

Python 3.11+ with discord.py, SQLite for her notebook, streamlink for live checks. Every change runs the tests on
GitHub (Python 3.11 and 3.13).

## About

**Mango** ([manguitoverde-a11y](https://github.com/manguitoverde-a11y)) created Pochi: her look, her personality
and every feature. The code was written together with Claude. Released under the [MIT License](LICENSE).
