from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.core.dependencies import get_session, CurrentUser
from app.core.security import hash_password, create_access_token, verify_password
from app.schemas.schemas import UserRegister, UserPublic, Token
from app.models.models import User
from sqlmodel import select
from app.core.config import settings
import logging

logger = logging.getLogger("devlink.auth")

router = APIRouter()

def send_welcome_email(username: str, email: str):
    # BackgroundTask runs AFTER the response is sent to the client
    logger.info(f"Sending welcome email to {email}")

@router.post("/token", response_model=Token, summary="Login", description="Authenticate user and return access token", operation_id="login")
async def login(
    session: Annotated[Session, Depends(get_session)],
    form_data: OAuth2PasswordRequestForm = Depends()
):
    # python-multipart is required for form parsing — add comment
    result = session.exec(select(User).where(User.username == form_data.username))
    user = result.one_or_none()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    access_token = create_access_token(subject=user.username)
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED, summary="Register", description="Create a new user account", operation_id="register", responses={409: {"description": "Username already taken"}})
async def register(
    user_data: UserRegister,
    background_tasks: BackgroundTasks,
    session: Annotated[Session, Depends(get_session)]
):
    existing = session.exec(select(User).where(User.username == user_data.username)).one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")
    hashed = hash_password(user_data.password)
    user = User(username=user_data.username, email=user_data.email, hashed_password=hashed)
    session.add(user)
    session.commit()
    session.refresh(user)
    background_tasks.add_task(send_welcome_email, user.username, user.email)
    return user

@router.get("/me", response_model=UserPublic, summary="Get current user", description="Get information about the current authenticated user", operation_id="get_me")
async def get_me(current_user: CurrentUser):
    return current_user