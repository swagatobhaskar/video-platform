import structlog
from typing import Annotated
from fastapi import FastAPI, Depends, status
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from prometheus_fastapi_instrumentator import Instrumentator

from app.core.config import get_settings, Settings
from app.core.database import engine
from app.core.logging import configure_logging

from app.middleware.logging_middleware import RequestLoggingMiddleware

from app.api.routes.user import router as UserRouter
from app.api.routes.auth import router as AuthRouter
from app.api.routes.video_upload import router as VideoUploadRouter
from app.api.routes.video import router as VideoRouter
from app.api.routes.category import router as CategoryRouter
from app.api.routes.series import router as SeriesRouter
from app.api.routes.thumbnail_upload import router as ThumbnailRouter
from app.api.routes.transcoded_upload import router as TranscodedVideoUploadRouter
from app.api.routes._task_routes import router as TaskRouter

from app.exceptions.base import AppException
from app.api.exception_handlers import app_exception_handler

settings = get_settings()

# Logging configuration should happen before application modules start emitting logs.
configure_logging()

logger = structlog.get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("application_started")
    # startup logic: create DB tables
    # print("START-UP")
    # async with engine.begin() as conn:
    #    await conn.run_sync(Base.metadata.create_all)
    
    # Base.metadata.create_all is no longer required
    # as database is now handled by Alembic (external to this code)
    yield   # The app runs during this time
    # Shutdown: do any cleanup here if needed
    logger.info("application_stopped")
    await engine.dispose()  # clean up

# app = FastAPI()   # lifespan wasn't passed into FastAPI !!!!!!!
app = FastAPI(lifespan=lifespan)

app.add_middleware(RequestLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(
    AppException,
    app_exception_handler,
)

instrumentor = Instrumentator(
    should_ignore_untemplated=True,
    should_group_status_codes=True,
    should_instrument_requests_inprogress=True,
)

instrumentor.instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

app.include_router(UserRouter)
app.include_router(AuthRouter)
app.include_router(VideoUploadRouter)
app.include_router(TranscodedVideoUploadRouter)
app.include_router(TaskRouter)
app.include_router(VideoRouter)
app.include_router(CategoryRouter)
app.include_router(SeriesRouter)
app.include_router(ThumbnailRouter)

# This ensures unexpected application exceptions are logged centrally.
@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception,
):
    logger.exception(
        "unhandled_application_exception",
        request_id=getattr(request.state, "request_id", None),
        method=request.method,
        path=request.url.path,
        exception_type=type(exc).__name__,
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal Server Error"
        },
        headers={
            "X-Request-ID": getattr(request.state, "request_id", "")
        },
    )

# Use settings as Dependency Injection
@app.get("/root", status_code=status.HTTP_200_OK)
def read_root(settings: Annotated[Settings, Depends(get_settings)]):
    
    return JSONResponse(
        status_code=status.HTTP_200_OK, 
        content= {
            "message": "Response from /root",
            "App name": settings.app_name,
            "env": settings.env,
            "debug": settings.debug,
        }
    )

@app.get("/health", status_code=200)
async def health():
    return {"status": "ok"}
