from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.dependencies import CurrentUser, rate_limit, get_session
from app.schemas.schemas import LinkCreate, LinkPublic
from app.models.models import Link
import logging

logger = logging.getLogger("devlink.links")

router = APIRouter()

@router.post("/", response_model=LinkPublic, status_code=status.HTTP_201_CREATED, summary="Create link", operation_id="create_link", dependencies=[Depends(rate_limit())])
async def create_link(
    link_data: LinkCreate,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_session)]
):
    link = Link(user_username=current_user.username, **link_data.model_dump())
    session.add(link)
    session.commit()
    session.refresh(link)
    return link

@router.get("/", response_model=list[LinkPublic], summary="List user links", operation_id="list_links")
async def list_links(current_user: CurrentUser):
    return current_user.links

@router.delete("/{link_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete link", operation_id="delete_link")
async def delete_link(
    link_id: int,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_session)]
):
    link = session.get(Link, link_id)
    if not link or link.user_username != current_user.username:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    session.delete(link)
    session.commit()