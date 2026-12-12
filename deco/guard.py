"""Protection for the router: no login retries and no connections while it applies a write.

The wait after a write follows deco-local (https://github.com/ukbodypilot/deco-local),
MIT License, Copyright (c) 2026 ukbodypilot.
"""
import time

from deco.errors import DecoError

SETTLE_LIMIT = 150
PROBE_INTERVAL = 5
NEVER_CLOSED_AFTER = 25


class Guard:
    def __init__(self, directory, clock=time.time, sleep=time.sleep):
        self.directory = directory
        self.clock = clock
        self.sleep = sleep
        self.login_failed = directory / "login-failed"
        self.writing = directory / "writing"
        self.host_key = directory / "host-key"

    def check(self):
        if self.login_failed.exists():
            raise DecoError("a login failed before; correct the credentials, "
                            "then run: python -m deco.cli unlock")
        if self.writing.exists() and self.clock() - float(self.writing.read_text()) < SETTLE_LIMIT:
            raise DecoError("the router is still applying a change, try again later")

    def record_login_failure(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        self.login_failed.touch()

    def unlock(self):
        self.login_failed.unlink(missing_ok=True)

    def trust_host_key(self, fingerprint, expected=""):
        """Compare with the configured or first seen fingerprint."""
        known = expected or (self.host_key.read_text() if self.host_key.exists() else "")
        if known and fingerprint != known.lower():
            raise DecoError(f"unexpected host key: {fingerprint}")
        self.directory.mkdir(parents=True, exist_ok=True)
        self.host_key.write_text(fingerprint)

    def record_write(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        self.writing.write_text(str(self.clock()))

    def wait_until_settled(self, is_open):
        """Wait until the port closes and opens again, or stays open long enough."""
        start = self.clock()
        was_closed = False
        while self.clock() - start < SETTLE_LIMIT:
            self.sleep(PROBE_INTERVAL)
            reachable = is_open()
            was_closed = was_closed or not reachable
            unaffected = not was_closed and self.clock() - start >= NEVER_CLOSED_AFTER
            if reachable and (was_closed or unaffected):
                self.writing.unlink(missing_ok=True)
                return True
        return False
