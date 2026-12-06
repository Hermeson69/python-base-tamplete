from __future__ import annotations

import base64
from collections import defaultdict
import re
import time
from urllib.parse import unquote_plus

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.infra.cache import cache_service

WAF_PATTERNS = (
    re.compile(r"(union\s+select|drop\s+table|--)", re.IGNORECASE),
    re.compile(r"(<script|javascript:)", re.IGNORECASE),
)

IGNORED_PATHS = ("/docs", "/redoc", "/openapi.json")
NO_CACHE_PATHS = ("/api/auth", "/api/health")


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class WafCdnMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        max_requests: int = 30,
        window_seconds: int = 60,
        cache_ttl: int = 60,
        blocked_ips: set[str] | None = None,
    ) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.cache_ttl = cache_ttl
        self.blocked_ips = blocked_ips or set()
        # Fallback em memória caso o Redis esteja indisponível
        self._mem_rate_limits: dict[tuple[str, str], list[float]] = defaultdict(list)
        self._mem_cache: dict[str, tuple[float, bytes, str]] = {}

    def _error(self, status: int, code: str, message: str, headers: dict | None = None):
        return JSONResponse(
            status_code=status,
            headers=headers,
            content={"error": {"code": code, "message": message}},
        )

    async def _check_rate_limit(self, client_ip: str, path: str, now: float) -> int | None:
        """Retorna retry_after em segundos se bloqueado, ou None se liberado."""
        redis_result = await cache_service.increment(
            f"rl:{client_ip}:{path}", ttl=self.window_seconds
        )
        if redis_result is not None:
            count, remaining_ttl = redis_result
            if count > self.max_requests:
                return max(1, remaining_ttl)
            return None

        # Fallback em memória
        key = (client_ip, path)
        timestamps = [
            t for t in self._mem_rate_limits[key] if now - t < self.window_seconds
        ]
        if len(timestamps) >= self.max_requests:
            self._mem_rate_limits[key] = timestamps
            return max(1, int(self.window_seconds - (now - timestamps[0])))
        timestamps.append(now)
        self._mem_rate_limits[key] = timestamps
        return None

    async def _get_cached(self, cache_key: str, now: float) -> tuple[bytes, str] | None:
        cached = await cache_service.get_json(f"cdn:{cache_key}")
        if cached is not None:
            return base64.b64decode(cached["body"]), cached["media_type"]

        mem_entry = self._mem_cache.get(cache_key)
        if mem_entry and now < mem_entry[0]:
            return mem_entry[1], mem_entry[2]
        return None

    async def _set_cached(
        self, cache_key: str, content: bytes, media_type: str, now: float
    ) -> None:
        stored = await cache_service.set_json(
            f"cdn:{cache_key}",
            {
                "body": base64.b64encode(content).decode("ascii"),
                "media_type": media_type,
            },
            ttl=self.cache_ttl,
        )
        if not stored:
            self._mem_cache[cache_key] = (now + self.cache_ttl, content, media_type)

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        if request.method == "OPTIONS" or path.startswith(IGNORED_PATHS):
            return await call_next(request)

        client_ip = get_client_ip(request)
        now = time.time()

        # 1. Bloqueio de IP
        if client_ip in self.blocked_ips:
            return self._error(403, "IP_BLOCKED", "Acesso bloqueado para este IP.")

        # 2. Rate Limiting (Redis + fallback memória)
        retry_after = await self._check_rate_limit(client_ip, path, now)
        if retry_after is not None:
            return self._error(
                429,
                "TOO_MANY_REQUESTS",
                f"Muitas requisições. Tente novamente em {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )

        # 3. WAF: Query & Body (SQLi / XSS)
        content_type = request.headers.get("content-type", "")
        body = (
            b""
            if content_type.startswith("multipart/form-data")
            else await request.body()
        )
        inspect_target = f"{unquote_plus(request.url.query)} {body.decode('utf-8', errors='ignore')}"
        if any(pattern.search(inspect_target) for pattern in WAF_PATTERNS):
            return self._error(403, "WAF_BLOCKED", "Requisição bloqueada pelo WAF.")

        # 4. CDN: Cache para GET público (Redis + fallback memória)
        can_cache = (
            request.method == "GET"
            and not path.startswith(NO_CACHE_PATHS)
            and not request.headers.get("authorization")
            and not request.cookies.get("access_token")
        )
        cache_key = str(request.url)

        if can_cache:
            cached = await self._get_cached(cache_key, now)
            if cached is not None:
                content, media_type = cached
                return Response(
                    content=content,
                    media_type=media_type,
                    headers={"X-Cache": "HIT"},
                )

        resp = await call_next(request)

        if can_cache and resp.status_code == 200:
            resp_body = b"".join([chunk async for chunk in resp.body_iterator])
            media_type = resp.headers.get("content-type", "application/octet-stream")
            await self._set_cached(cache_key, resp_body, media_type, time.time())
            return Response(
                content=resp_body,
                status_code=200,
                media_type=media_type,
                headers={"X-Cache": "MISS"},
            )

        return resp
