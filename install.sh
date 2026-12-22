#!/usr/bin/env bash
# Pochi on Discord: one command sets her up on the Pi. Safe to run again: it repairs and updates her.
#
#   curl -sSL https://raw.githubusercontent.com/manguitoverde-a11y/Pochi-Discord/main/install.sh | bash
#
# If Telegram Pochi already ran Discord on this Pi, her giveaways, corner, warnings, log channels, live alerts
# and the bot token move over by themselves. Otherwise it asks for the bot token once.
set -euo pipefail

REPO="https://github.com/manguitoverde-a11y/Pochi-Discord.git"
APP="$HOME/pochi-discord"
UNIT_DIR="$HOME/.config/systemd/user"
TOKEN="$HOME/.local/share/pochi-discord/secrets/discord.json"
OLD_TOKEN="$HOME/.local/share/pochi/secrets/discord.json"
LOG="$HOME/pochi-discord-install.log"

say() { printf '\n\033[1;35m💕 %s\033[0m\n' "$*"; }
ok()  { printf '   ✅ %s\n' "$*"; }
die() { printf '\n❌ %s\n   (details in %s)\n' "$*" "$LOG" >&2; exit 1; }

[ "$(id -u)" -ne 0 ] || die "Run this as your normal user, not with sudo."
command -v apt-get >/dev/null || die "This installer is for Raspberry Pi OS (or Debian/Ubuntu)."
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
: > "$LOG"

say "1/4 Git and Python"
if ! command -v git >/dev/null || ! python3 -c "import venv" 2>/dev/null; then
  sudo apt-get update -q >>"$LOG" 2>&1 || die "Couldn't check for packages (is the Pi online?)"
  sudo apt-get install -y -q git python3-venv >>"$LOG" 2>&1 || die "Couldn't install git or Python"
fi
ok "ready"

say "2/4 Pochi's code"
if [ -d "$APP/.git" ]; then
  git -C "$APP" pull --ff-only -q >>"$LOG" 2>&1 || die "Couldn't update the code (files changed on the Pi?)"
else
  git clone -q "$REPO" "$APP" >>"$LOG" 2>&1 || die "Couldn't download the code (is the repo public?)"
fi
[ -x "$APP/.venv/bin/python" ] || python3 -m venv "$APP/.venv" >>"$LOG" 2>&1 || die "Couldn't make the Python folder"
"$APP/.venv/bin/python" -m pip install -q --upgrade pip >>"$LOG" 2>&1 || true
"$APP/.venv/bin/python" -m pip install -q -r "$APP/requirements.txt" >>"$LOG" 2>&1 || die "Couldn't install the packages"
ok "code in $APP"

say "3/4 The bot token"
if [ -f "$TOKEN" ]; then
  ok "already saved"
elif [ -f "$OLD_TOKEN" ]; then
  ok "found Telegram Pochi's: it moves over on the first start"
else
  { : </dev/tty; } 2>/dev/null || die "Run this in a terminal: it needs to ask for the token."
  "$APP/.venv/bin/python" -m pochi_discord token </dev/tty || die "No token saved. Run the installer again."
fi

say "4/4 Start at boot"
mkdir -p "$UNIT_DIR"
cp "$APP/deploy/pochi-discord.service" "$UNIT_DIR/"
systemctl --user daemon-reload
systemctl --user enable -q pochi-discord
systemctl --user restart pochi-discord
loginctl enable-linger "$USER" >/dev/null 2>&1 || sudo loginctl enable-linger "$USER" >/dev/null 2>&1 || true
ok "running"

say "Done 🎉 Pochi is moving in on Discord."
echo "   Her log:  journalctl --user -u pochi-discord -f"
echo "   On Discord, the owner can use /status, /update and /restart."
