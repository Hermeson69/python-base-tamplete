from __future__ import annotations

from collections import defaultdict
import re
import time
from urllib.parse import unquote_plus

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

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
        self.rate_limits: dict[tuple[str, str], list[float]] = defaultdict(list)
        self.cache: dict[str, tuple[float, bytes, str]] = {}

    def _error(self, status: int, code: str, message: str, headers: dict | None = None):
        return JSONResponse(
            status_code=status,
            headers=headers,
            content={"error": {"code": code, "message": message}},
        )

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        if request.method == "OPTIONS" or path.startswith(IGNORED_PATHS):
            return await call_next(request)

        client_ip = get_client_ip(request)
        now = time.time()

        # 1. Bloqueio de IP
        if client_ip in self.blocked_ips:
            return self._error(403, "IP_BLOCKED", "Acesso bloqueado para este IP.")

        # 2. Rate Limiting (por IP + rota)
        key = (client_ip, path)
        timestamps = [t for t in self.rate_limits[key] if now - t < self.window_seconds]
        if len(timestamps) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - timestamps[0])))
            self.rate_limits[key] = timestamps
            return self._error(
                429,
                "TOO_MANY_REQUESTS",
                f"Muitas requisições. Tente novamente em {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )
        timestamps.append(now)
        self.rate_limits[key] = timestamps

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

        # 4. CDN: Cache para GET público (sem auth)
        can_cache = (
            request.method == "GET"
            and not path.startswith(NO_CACHE_PATHS)
            and not request.headers.get("authorization")
            and not request.cookies.get("access_token")
        )
        cache_key = str(request.url)

        if can_cache and cache_key in self.cache:
            expires_at, content, media_type = self.cache[cache_key]
            if now < expires_at:
                return Response(
                    content=content,
                    media_type=media_type,
                    headers={"X-Cache": "HIT"},
                )

        resp = await call_next(request)

        if can_cache and resp.status_code == 200:
            resp_body = b"".join([chunk async for chunk in resp.body_iterator])
            media_type = resp.headers.get("content-type", "application/octet-stream")
            self.cache[cache_key] = (now + self.cache_ttl, resp_body, media_type)
            return Response(
                content=resp_body,
                status_code=200,
                media_type=media_type,
                headers={"X-Cache": "MISS"},
            )

        return resp
