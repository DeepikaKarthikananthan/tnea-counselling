"""Very small in-process rate limiter stub (replace with Redis in production)."""

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


@dataclass
class _RateState:
    """Tracks request timestamps per client IP inside this worker only."""

    hits: defaultdict[str, list[float]] = field(default_factory=lambda: defaultdict(list))


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Soft guard: allows up to `max_requests` per `window_seconds` per client IP.
    Not suitable for multi-node deployment without a shared store.
    """

    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60) -> None:
        super().__init__(app)
        self._max_requests = max_requests
        self._window = window_seconds
        self._state = _RateState()

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window_start = now - self._window
        bucket = self._state.hits[client_ip]
        bucket[:] = [t for t in bucket if t >= window_start]
        bucket.append(now)
        if len(bucket) > self._max_requests:
            return Response(content="Too Many Requests", status_code=429)
        return await call_next(request)
