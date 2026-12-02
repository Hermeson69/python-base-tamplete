from __future__ import annotations

import asyncio
from collections import deque
import ipaddress
import math
import time
from typing import Iterable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response
from starlette.types import ASGIApp


def get_client_ip(request: Request) -> str:
    """Extrai o IP real do cliente considerando proxies (Nginx / CDN)."""
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()

    if request.client and request.client.host:
        return request.client.host

    return "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware único de Rate Limit + Bloqueio por IP (anti-flood / DoS / brute force).

    - Bloqueia imediatamente IPs/CIDRs presentes em `blocked_ips`.
    - Conta requisições por `(IP, rota)` em janela deslizante (`max_requests` em `window_seconds`).
    - Se o mesmo IP estourar o limite na rota, bloqueia temporariamente por `block_duration_seconds`
      retornando 429 Too Many Requests com header `Retry-After`.
    """

    def __init__(
        self,
        app: ASGIApp,
        max_requests: int = 20,
        window_seconds: int = 10,
        block_duration_seconds: int = 60,
        blocked_ips: Iterable[str] | None = None,
        allowed_ips: Iterable[str] | None = None,
        excluded_paths: Iterable[str] = ("/docs", "/redoc", "/openapi.json"),
    ) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.block_duration_seconds = block_duration_seconds
        self.excluded_paths = tuple(excluded_paths)

        self._static_ips: set[str] = set()
        self._static_networks: list[
            ipaddress.IPv4Network | ipaddress.IPv6Network
        ] = []
        self._allowed_ips: set[str] = {
            ip.strip() for ip in (allowed_ips or []) if ip.strip()
        }

        for entry in blocked_ips or []:
            cleaned = entry.strip()
            if not cleaned:
                continue
            if "/" in cleaned:
                try:
                    self._static_networks.append(
                        ipaddress.ip_network(cleaned, strict=False)
                    )
                except ValueError:
                    continue
            else:
                self._static_ips.add(cleaned)

        self._lock = asyncio.Lock()
        self._requests: dict[tuple[str, str], deque[float]] = {}
        self._blocked_until: dict[tuple[str, str], float] = {}

    def _is_statically_blocked(self, ip: str) -> bool:
        if ip in self._static_ips:
            return True
        if self._static_networks:
            try:
                addr = ipaddress.ip_address(ip)
                return any(addr in net for net in self._static_networks)
            except ValueError:
                return False
        return False

    async def _check_and_record(
        self, key: tuple[str, str], now: float
    ) -> tuple[int | None, int]:
        """Retorna (retry_after_seconds | None, remaining_requests)."""
        async with self._lock:
            blocked_until = self._blocked_until.get(key)
            if blocked_until is not None:
                if now < blocked_until:
                    return max(1, math.ceil(blocked_until - now)), 0
                self._blocked_until.pop(key, None)
                self._requests.pop(key, None)

            timestamps = self._requests.setdefault(key, deque())
            cutoff = now - self.window_seconds
            while timestamps and timestamps[0] < cutoff:
                timestamps.popleft()

            if len(timestamps) >= self.max_requests:
                self._blocked_until[key] = now + self.block_duration_seconds
                timestamps.clear()
                return self.block_duration_seconds, 0

            timestamps.append(now)
            remaining = max(0, self.max_requests - len(timestamps))
            return None, remaining

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.method == "OPTIONS" or any(
            request.url.path.startswith(p) for p in self.excluded_paths
        ):
            return await call_next(request)

        client_ip = get_client_ip(request)
        if client_ip in self._allowed_ips:
            return await call_next(request)

        if self._is_statically_blocked(client_ip):
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "IP_BLOCKED",
                        "message": "Acesso bloqueado para este endereço IP.",
                    }
                },
            )

        key = (client_ip, request.url.path)
        retry_after, remaining = await self._check_and_record(key, time.monotonic())
        if retry_after is not None:
            return JSONResponse(
                status_code=429,
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self.max_requests),
                    "X-RateLimit-Remaining": "0",
                },
                content={
                    "error": {
                        "code": "TOO_MANY_REQUESTS",
                        "message": f"Muitas requisições em pouco tempo. Tente novamente em {retry_after} segundos.",
                    }
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
