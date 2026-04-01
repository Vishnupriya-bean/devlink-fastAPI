from typing import Optional, AsyncGenerator, Annotated
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, func
import asyncio
from app.core.dependencies import CurrentUser, PaginationDep, rate_limit, get_session
from app.schemas.schemas import ProjectCreate, ProjectPublic, ProjectFilter, PaginatedResponse
from app.models.models import Project, User
import logging

logger = logging.getLogger("devlink.projects")

router = APIRouter()

@router.post("/", response_model=ProjectPublic, status_code=status.HTTP_201_CREATED, summary="Create project", operation_id="create_project")
async def create_project(
    project_data: ProjectCreate,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_session)]
):
    project = Project(user_username=current_user.username, **project_data.model_dump())
    session.add(project)
    session.commit()
    session.refresh(project)
    return project

@router.get("/", response_model=PaginatedResponse, summary="List projects", operation_id="list_projects")
async def list_projects(
    session: Annotated[Session, Depends(get_session)],
    pagination: PaginationDep,
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
    q: Annotated[Optional[str], Query(deprecated=True, description="[DEPRECATED] Use 'search' instead")] = None
):
    # Handle deprecated query param
    effective_search = search or q
    query = select(Project)
    if effective_search:
        query = query.where(Project.title.contains(effective_search) | Project.description.contains(effective_search))
    if status_filter:
        query = query.where(Project.status == status_filter)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    projects = session.exec(query.offset((pagination.page - 1) * pagination.limit).limit(pagination.limit)).all()
    return {
        "items": [ProjectPublic.model_validate(p) for p in projects],
        "total": total,
        "page": pagination.page,
        "limit": pagination.limit
    }

@router.post("/{project_id}/star", dependencies=[Depends(rate_limit())], summary="Star project", operation_id="star_project")
async def star_project(
    project_id: int,
    background_tasks: BackgroundTasks,
    session: Annotated[Session, Depends(get_session)]
):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    project.stars += 1
    session.commit()
    background_tasks.add_task(notify_star_event, project_id, project.stars)

@router.get("/stream/stars", summary="Stream star events", operation_id="stream_stars")
async def stream_stars():
    # Stream SSE with FastAPI
    async def event_generator() -> AsyncGenerator[str, None]:
        yield "data: {connected}\n\n"
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30)
                yield f"data: {event}\n\n"
            except asyncio.TimeoutError:
                yield "data: {heartbeat}\n\n"  # heartbeat on timeout
    return StreamingResponse(event_generator(), media_type="text/event-stream")

# Background task for SSE
star_queue = asyncio.Queue()

async def notify_star_event(project_id: int, stars: int):
    await star_queue.put(f"project {project_id} now has {stars} stars")