"""In-process sliding-window login rate limiter compliant with D08 (no Redis) and OpenAPI E429."""

import time
from collections import deque
from threading import Lock


class LoginRateLimiter:
    """Tracks failed login attempts per `(client_key, login)` and per `client_key` in memory."""

    def __init__(
        self,
        *,
        max_failures_per_account: int = 10,
        max_failures_per_client: int = 30,
        window_seconds: int = 60,
    ) -> None:
        self._max_failures_per_account = max_failures_per_account
        self._max_failures_per_client = max_failures_per_client
        self._window_seconds = window_seconds
        self._account_failures: dict[tuple[str, str], deque[float]] = {}
        self._client_failures: dict[str, deque[float]] = {}
        self._lock = Lock()

    def _prune(self, bucket: deque[float], now: float) -> None:
        cutoff = now - self._window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def is_limited(self, *, client_key: str, login_normalized: str) -> bool:
        now = time.monotonic()
        with self._lock:
            account_bucket = self._account_failures.get((client_key, login_normalized))
            if account_bucket is not None:
                self._prune(account_bucket, now)
                if len(account_bucket) >= self._max_failures_per_account:
                    return True

            client_bucket = self._client_failures.get(client_key)
            if client_bucket is not None:
                self._prune(client_bucket, now)
                if len(client_bucket) >= self._max_failures_per_client:
                    return True
        return False

    def record_failure(self, *, client_key: str, login_normalized: str) -> None:
        now = time.monotonic()
        with self._lock:
            account_key = (client_key, login_normalized)
            account_bucket = self._account_failures.setdefault(account_key, deque())
            self._prune(account_bucket, now)
            account_bucket.append(now)

            client_bucket = self._client_failures.setdefault(client_key, deque())
            self._prune(client_bucket, now)
            client_bucket.append(now)

    def reset_account(self, *, client_key: str, login_normalized: str) -> None:
        with self._lock:
            self._account_failures.pop((client_key, login_normalized), None)

    def clear(self) -> None:
        with self._lock:
            self._account_failures.clear()
            self._client_failures.clear()
