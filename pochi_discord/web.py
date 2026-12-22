"""Plain web requests (the stdlib, in a thread), and the check that a link isn't on the home network."""
from __future__ import annotations

import asyncio
import ipaddress
import socket
import urllib.error
import urllib.request
from typing import Awaitable, Callable, Mapping
from urllib.parse import urlsplit

from .errors import HttpFailed, InvalidInput, TimedOut

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/160.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
}
LOCAL_SUFFIXES = (".local", ".lan", ".home", ".internal", ".localdomain", ".home.arpa")
Resolver = Callable[[str], Awaitable[list[str]]]


class HttpClient:
    def _open(self, url: str, headers: Mapping[str, str] | None, timeout: float):
        request = urllib.request.Request(url, headers={**BROWSER_HEADERS, **(headers or {})})
        return urllib.request.build_opener().open(request, timeout=timeout)

    def _final_url_sync(self, url, headers, timeout) -> str:
        try:
            with self._open(url, headers, timeout) as resp:
                return resp.geturl()
        except urllib.error.HTTPError as e:
            raise HttpFailed(f"HTTP {e.code}") from None
        except (socket.timeout, TimeoutError):
            raise TimedOut("resolve") from None
        except urllib.error.URLError as e:
            raise HttpFailed(str(e.reason)) from None

    async def final_url(self, url: str, *, headers: Mapping[str, str] | None = None, timeout: float = 20) -> str:
        """Where a link really goes, after redirects (short links, share links)."""
        return await asyncio.to_thread(self._final_url_sync, url, headers, timeout)

    def _get_text_sync(self, url, headers, timeout, max_bytes) -> str:
        try:
            with self._open(url, headers, timeout) as resp:
                raw = resp.read(max_bytes)
                charset = resp.headers.get_content_charset() or "utf-8"
        except urllib.error.HTTPError as e:
            raise HttpFailed(f"HTTP {e.code}") from None
        except (socket.timeout, TimeoutError):
            raise TimedOut("page") from None
        except (urllib.error.URLError, ValueError) as e:
            raise HttpFailed(str(e)) from None
        try:
            return raw.decode(charset, errors="replace")
        except LookupError:
            return raw.decode("utf-8", errors="replace")

    async def get_text(self, url: str, *, timeout: float = 15, headers: Mapping[str, str] | None = None,
                       max_bytes: int = 3_000_000) -> str:
        """A web page's text (the first `max_bytes` of it), as a browser would ask for it."""
        return await asyncio.to_thread(self._get_text_sync, url, headers, timeout, max_bytes)


async def system_resolve(host: str) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return [info[4][0] for info in infos]


def _is_local_ip(text: str) -> bool:
    try:
        ip = ipaddress.ip_address(text.split("%")[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return not ip.is_global or ip.is_multicast


async def ensure_public(url: str, resolve: Resolver = system_resolve) -> None:
    """InvalidInput if the link points at the home network or the Pi itself (router, NAS, localhost...)."""
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    if not host:
        return
    if host == "localhost" or host.endswith(".localhost") or host.endswith(LOCAL_SUFFIXES) or _is_local_ip(host):
        raise InvalidInput("that link points at a private network")
    try:
        addresses = await asyncio.wait_for(resolve(host), timeout=10)
    except (OSError, asyncio.TimeoutError, UnicodeError):
        return
    if any(_is_local_ip(a) for a in addresses):
        raise InvalidInput("that link points at a private network")
