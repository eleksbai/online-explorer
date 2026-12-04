"""Optional password protection backed by in-memory session tokens.

The password is only meant to keep casual visitors out of a shared
directory: traffic is not encrypted and tokens live in process memory.
"""

from __future__ import annotations

import secrets
import threading
import time
from typing import Dict, Optional

#: Name of the session cookie. It is a *session* cookie (no max-age), so the
#: browser drops it when the tab/window closes; the server keeps a TTL as a
#: backstop for tokens that outlive the browser session.
COOKIE_NAME = "oe_session"

#: How long a token stays valid on the server side (12 hours).
DEFAULT_SESSION_TTL = 12 * 60 * 60.0

#: Small delay applied to rejected logins to slow down guessing.
FAILED_LOGIN_DELAY = 0.25


class SessionStore:
    """Issue and validate opaque bearer tokens for one password."""

    def __init__(self, password: str, ttl: float = DEFAULT_SESSION_TTL) -> None:
        self._password = password.encode("utf-8")
        self._ttl = max(float(ttl), 0.0)
        self._tokens: Dict[str, float] = {}
        self._lock = threading.Lock()

    @property
    def ttl(self) -> float:
        return self._ttl

    def check_password(self, candidate: str) -> bool:
        """Compare in constant time; accepts non-ASCII passwords."""
        return secrets.compare_digest(self._password, (candidate or "").encode("utf-8"))

    def issue(self) -> str:
        """Create a fresh token for a successful login."""
        token = secrets.token_urlsafe(32)
        expires = time.monotonic() + self._ttl
        with self._lock:
            self._purge(time.monotonic())
            self._tokens[token] = expires
        return token

    def valid(self, token: Optional[str]) -> bool:
        """Return True when *token* exists and has not expired."""
        if not token:
            return False
        now = time.monotonic()
        with self._lock:
            expires = self._tokens.get(token)
            if expires is None:
                return False
            if expires <= now:
                self._tokens.pop(token, None)
                return False
            return True

    def revoke(self, token: Optional[str]) -> None:
        """Invalidate a single token (logout / lock)."""
        if not token:
            return
        with self._lock:
            self._tokens.pop(token, None)

    def _purge(self, now: float) -> None:
        expired = [token for token, expires in self._tokens.items() if expires <= now]
        for token in expired:
            del self._tokens[token]
