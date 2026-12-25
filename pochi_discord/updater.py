"""/update: pull the latest code from GitHub, refresh streamlink, and say whether a restart is needed.

Only fast-forwards (never merges or overwrites). If someone edited files on the Pi, it stops and says which."""
from __future__ import annotations

import logging
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)
TOOLS = ["streamlink"]   # live alerts run it fresh each time


def clip(text: str, width: int = 60) -> str:
    return text if len(text) <= width else text[:width - 1].rstrip() + "…"


@dataclass
class UpdateResult:
    ok: bool
    message: str = ""
    commits: list[str] = field(default_factory=list)
    tools_updated: bool = False

    @property
    def restart(self) -> bool:
        return self.ok and (bool(self.commits) or self.tools_updated)


async def self_update(runner, repo: Path, python: Path, timeout: float = 600) -> UpdateResult:
    if not (repo / ".git").exists():
        return UpdateResult(False, "This copy wasn't installed with git, so it can't update itself. "
                                   "Install me with install.sh once.")

    async def git(*args: str):
        return await runner.run(["git", *args], timeout=timeout, stage="update", cwd=repo)

    try:
        old = (await git("rev-parse", "HEAD")).stdout.strip()
        if (await git("fetch", "--quiet", "origin")).returncode != 0:
            return UpdateResult(False, "Couldn't reach GitHub. Check the Pi's internet connection.")
        dirty = [line[3:] for line in (await git("status", "--porcelain", "--untracked-files=no")).stdout.splitlines()
                 if line.strip()]
        if dirty:
            return UpdateResult(False, "Files were changed on the Pi, so I didn't touch anything: "
                                       + ", ".join(dirty) + f". Undo them with: git -C {repo} checkout .")
        new = (await git("rev-parse", "@{u}")).stdout.strip()
        commits: list[str] = []
        if new and new != old:
            log_out = (await git("log", "--format=%h %s", f"{old}..{new}")).stdout
            commits = [line.split(" ", 1)[1] if " " in line else line for line in log_out.splitlines() if line]
            changed = (await git("diff", "--name-only", old, new)).stdout.split()
            if "requirements.txt" in changed:   # packages first: if they fail, the old code stays as it was
                wanted = await git("show", f"{new}:requirements.txt")
                with tempfile.TemporaryDirectory() as tmp:
                    reqs = Path(tmp) / "requirements.txt"
                    reqs.write_text(wanted.stdout)
                    pip = await runner.run([str(python), "-m", "pip", "install", "--quiet", "-r", str(reqs)],
                                           timeout=timeout, stage="update", cwd=repo)
                if wanted.returncode != 0 or pip.returncode != 0:
                    return UpdateResult(False, "The new version's packages didn't install, so I stayed on the "
                                               "version I had. Try /update again in a few minutes.")
            if (await git("merge", "--ff-only", new)).returncode != 0:
                return UpdateResult(False, "GitHub's version can't be applied cleanly (fast-forward failed).")
            log.info("Updated code: %d new change(s)", len(commits))
        tools = await runner.run([str(python), "-m", "pip", "install", "--upgrade", *TOOLS],
                                 timeout=timeout, stage="update", cwd=repo)
        updated = tools.returncode == 0 and "Successfully installed" in tools.stdout
        if updated:
            log.info("Updated download tools")
        return UpdateResult(True, commits=commits, tools_updated=updated)
    except Exception as e:  # timeouts, git missing, ...
        log.exception("update failed")
        return UpdateResult(False, f"The update stopped unexpectedly ({type(e).__name__}). Check the logs.")


def update_reply(r: UpdateResult, shown: int = 10) -> str:
    """What the admin sees after /update (plain words, no persona)."""
    if not r.ok:
        return f"❌ {r.message}"
    if not r.restart:
        return "✅ Already up to date. Nothing to restart."
    lines = []
    if r.commits:
        n = len(r.commits)
        lines.append(f"⬆️ {n} new change{'s' if n != 1 else ''}:")
        lines += [clip("• " + re.split(r";| \(", c, maxsplit=1)[0]) for c in r.commits[:shown]]
        if n > shown:
            lines.append(f"…and {n - shown} more")
    if r.tools_updated:
        lines.append("🔧 streamlink updated.")
    lines.append("🔄 Restarting… back in ~15 s")
    return "\n".join(lines)
