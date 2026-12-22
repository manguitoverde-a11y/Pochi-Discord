"""Pochi's own errors on Discord."""


class BadToken(Exception):
    """Discord refused the bot token."""


class InvalidInput(Exception):
    """A link Pochi won't open (it points at the home network)."""


class TimedOut(Exception):
    def __init__(self, stage: str = ""):
        self.stage = stage
        super().__init__(f"timed out ({stage})" if stage else "timed out")


class HttpFailed(Exception):
    """A web request failed (HTTP error, no connection)."""
