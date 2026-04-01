from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from typing import Annotated, Optional
from app.core.dependencies import CurrentUser, PaginationDep, get_cache, get_session, DBSession
from app.core.security import hash_password
from app.schemas.schemas import UserPublic, ProfileCreate, ProfileUpdate, ProfilePublic, PaginatedResponse, UserUpdate
from app.models.models import User, Profile, Link, Project
from app.core.config import settings
from cachetools import TTLCache
import logging

logger = logging.getLogger("devlink.users")

router = APIRouter()

# ORDER MATTERS — this is critical, add a prominent comment block:
# "PATH PARAMETER ORDER: /users/me MUST be defined BEFORE /users/{user_id}.
#  If {user_id} route comes first, FastAPI matches /users/me and passes the
#  string 'me' as user_id. Since user_id is typed as int, Pydantic raises a
#  422 Unprocessable Entity. Defining /me first prevents this."

@router.get("/me", response_model=UserPublic, summary="Get current user", operation_id="get_current_user")
async def get_me(current_user: CurrentUser):
    return current_user

@router.patch("/me", response_model=UserPublic, summary="Update current user", operation_id="update_current_user")
async def update_me(
    user_update: UserUpdate,
    current_user: CurrentUser,
    session: DBSession
):
    if user_update.email:
        current_user.email = user_update.email
    if user_update.password:
        current_user.hashed_password = hash_password(user_update.password)
    session.commit()
    session.refresh(current_user)
    return current_user

@router.get("/{user_id}", response_model=UserPublic, summary="Get user by ID", operation_id="get_user_by_id")
async def get_user(user_id: int, session: DBSession):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user

@router.get("/", response_model=PaginatedResponse, summary="List users", operation_id="list_users")
async def list_users(
    session: Annotated[Session, Depends(get_session)],
    pagination: PaginationDep,
    is_active: Annotated[Optional[bool], Query(description="Filter by active status")] = None,
    role: Annotated[Optional[str], Query(description="Filter by role")] = None
):
    # These appear automatically in OpenAPI /docs as typed query params
    query = select(User)
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    if role:
        query = query.where(User.role == role)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    users = session.exec(query.offset((pagination.page - 1) * pagination.limit).limit(pagination.limit)).all()
    return {
        "items": [UserPublic.model_validate(u) for u in users],
        "total": total,
        "page": pagination.page,
        "limit": pagination.limit
    }

@router.post("/me/profile", response_model=ProfilePublic, status_code=status.HTTP_201_CREATED, summary="Create profile", operation_id="create_profile")
async def create_profile(
    profile_data: ProfileCreate,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_session)]
):
    if current_user.profile:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Profile already exists")
    profile = Profile(user_username=current_user.username, **profile_data.model_dump())
    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile

@router.patch("/me/profile", response_model=ProfilePublic, summary="Update profile", operation_id="update_profile")
async def update_profile(
    profile_data: ProfileUpdate,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_session)]
):
    if not current_user.profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    for k, v in profile_data.model_dump(exclude_unset=True).items():
        setattr(current_user.profile, k, v)
    session.commit()
    session.refresh(current_user.profile)
    return current_user.profile

@router.get("/{user_id}/portfolio", response_model=dict, summary="Get user portfolio", operation_id="get_portfolio")
async def get_portfolio(user_id: int, session: Annotated[Session, Depends(get_session)], cache: Annotated[TTLCache, Depends(get_cache)]):
    cache_key = f"portfolio:{user_id}"
    if cache_key in cache:
        return cache[cache_key]
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    portfolio = {
        "user": UserPublic.model_validate(user),
        "profile": ProfilePublic.model_validate(user.profile) if user.profile else None,
        "links": [LinkPublic.model_validate(l) for l in user.links],
        "projects": [ProjectPublic.model_validate(p) for p in user.projects],
    }
    cache[cache_key] = portfolio
    return JSONResponse(portfolio)