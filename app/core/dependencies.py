from typing import Annotated, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from cachetools import TTLCache
import time
from collections import defaultdict
from app.db.engine import get_session
from app.models.models import User
from app.core.config import settings
from app.core.security import decode_access_token
from sqlmodel import select

# OAuth2PasswordBearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")
# Extracts Bearer token from Authorization header automatically.
# tokenUrl tells OpenAPI docs where users go to log in.

# DBSession
DBSession = Annotated[Session, Depends(get_session)]

# Caching
_cache = TTLCache(maxsize=512, ttl=settings.cache_ttl)

def get_cache() -> TTLCache:
    return _cache

# Rate Limiting
_rate_limits = defaultdict(list)

def reset_rate_limits():
    # Helper to reset IP-based counters (useful for tests)
    _rate_limits.clear()

def rate_limit(max_requests: int = None):
    if max_requests is None:
        max_requests = settings.rate_limit_per_minute
    async def _check(request: Request):
        client_ip = request.client.host if request.client else "test_client"
        route_key = f"{client_ip}:{request.url.path}"
        now = time.time()
        # Keep only timestamps within the last minute per client+route
        _rate_limits[route_key] = [t for t in _rate_limits[route_key] if now - t < 60]
        if len(_rate_limits[route_key]) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={"Retry-After": "60"}
            )
        _rate_limits[route_key].append(now)
    return _check

# Pagination
from app.schemas.schemas import PaginationParams

def get_pagination(page: int = 1, limit: int = 20) -> PaginationParams:
    return PaginationParams(page=page, limit=limit)

PaginationDep = Annotated[PaginationParams, Depends(get_pagination)]

# Get Current User
async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: DBSession) -> User:
    try:
        username = decode_access_token(token)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = session.exec(select(User).where(User.username == username)).one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user

async def get_current_active_user(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    return current_user

async def require_admin(current_user: Annotated[User, Depends(get_current_active_user)]) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")
    return current_user

# Annotated Shortcuts
CurrentUser = Annotated[User, Depends(get_current_active_user)]
AdminUser = Annotated[User, Depends(require_admin)]