"""Run a program (streamlink, git, pip) with a time limit. Tests swap in a fake runner."""
from __future__ import annotations

import asyncio
import os
import shutil
import signal
import sys
from dataclasses import dataclass
from pathlib import Path

from .errors import TimedOut


@dataclass
class RunResult:
    returncode: int
    stdout: str
    stderr: str


def resolve_binary(name: str) -> str:
    """Prefer tools installed next to this Python (the venv), so PATH needn't include the venv."""
    return shutil.which(name, path=os.path.dirname(sys.executable)) or shutil.which(name) or name


class SubprocessRunner:
    async def run(self, argv: list[str], *, timeout: float, stage: str = "", cwd: Path | None = None) -> RunResult:
        argv = [resolve_binary(str(argv[0])), *map(str, argv[1:])]
        try:
            proc = await asyncio.create_subprocess_exec(*argv, cwd=cwd, stdin=asyncio.subprocess.DEVNULL,
                                                        stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.PIPE, start_new_session=True)
        except FileNotFoundError:
            return RunResult(127, "", f"{argv[0]}: not found")
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except (asyncio.TimeoutError, asyncio.CancelledError) as e:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            await proc.wait()
            if isinstance(e, asyncio.CancelledError):
                raise
            raise TimedOut(stage) from None
        return RunResult(proc.returncode or 0, out.decode(errors="replace"), err.decode(errors="replace"))
