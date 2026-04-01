from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time
import uuid
import logging

logger = logging.getLogger("devlink.middleware")

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    # This is equivalent to @app.middleware("http") but as a reusable class
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        start_time = time.perf_counter()
        
        response = await call_next(request)
        
        duration = (time.perf_counter() - start_time) * 1000  # ms
        logger.info(
            f"{request.method} {request.url.path} {response.status_code} {duration:.2f}ms",
            extra={"request_id": request_id}
        )
        
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration:.2f}ms"
        
        return response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    # Security Best Practice: always set these headers in production
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        return response