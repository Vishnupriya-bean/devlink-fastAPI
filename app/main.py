import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import ValidationError
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import RequestLoggingMiddleware, SecurityHeadersMiddleware
from app.core.exceptions import http_exception_handler, validation_exception_handler, devlink_exception_handler, DevLinkException
from app.db.engine import create_db_and_tables
from app.api.v1.router import api_router
from app.api.v2.router import api_router_v2

# Lifespan Events
@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger = logging.getLogger("devlink.main")
    logger.info("Starting DevLink API...")
    create_db_and_tables()  # startup
    yield
    logger.info("Shutting down DevLink API...")  # shutdown

# FastAPI App
app = FastAPI(
    title="DevLink API",
    description="""
    DevLink — Developer Portfolio & Link-in-Bio API

    A backend API where developers can register, create a public portfolio page,
    add social links, showcase projects, and receive skill endorsements.
    Visitors can star projects, click links, and watch live viewer counts.
    """,
    version=settings.app_version,
    contact={
        "name": "DevLink Support",
        "email": "support@devlink.com",
    },
    openapi_tags=[
        {"name": "auth", "description": "Authentication endpoints"},
        {"name": "users", "description": "User management"},
        {"name": "projects", "description": "Project management"},
        {"name": "links", "description": "Social links"},
        {"name": "ws", "description": "WebSocket connections"},
    ],
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# CORSMiddleware comes from Starlette — FastAPI is built on Starlette

# Middleware
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

# Exception Handlers
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(ValidationError, validation_exception_handler)
app.add_exception_handler(DevLinkException, devlink_exception_handler)

# Routers — API Versioning
app.include_router(api_router, prefix="/api/v1")
app.include_router(api_router_v2, prefix="/api/v2")
# Two router prefixes = API versioning. v2 can change behavior without breaking v1 clients.

# StaticFiles
app.mount("/static", StaticFiles(directory="app/static"), name="static")
# StaticFiles serves the /static directory — useful for a minimal frontend

# Custom Response Classes
@app.get("/api/v1/health")
async def health_check():
    return JSONResponse({"status": "ok", "version": settings.app_version})

# Root Route
@app.get("/")
async def root():
    return FileResponse("app/static/index.html")