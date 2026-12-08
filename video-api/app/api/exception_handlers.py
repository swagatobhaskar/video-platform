from fastapi import Request
from fastapi.responses import JSONResponse
from typing import cast

from app.exceptions.base import AppException

import logging

logger = logging.getLogger(__name__)

async def app_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:

    app_exc = cast(AppException, exc)
    
    logger.warning("%s %s -> %s: %s", request.method, request.url.path, app_exc.error_code, app_exc.message)

    return JSONResponse(
        status_code=app_exc.status_code,
        content = {
            "success": False,
            "error": app_exc.error_code,
            "message": str(app_exc.message),
        },
    )
"""
async def upload_not_found_handler(request: Request, exc: UploadSessionNotFound):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "error": "UPLOAD_SESSION_NOT_FOUND",
            "message": "Upload session was not found.",
        },
    )


async def upload_already_completed_handler(
    request: Request,
    exc: UploadAlreadyCompleted,
):
    return JSONResponse(
        status_code=409,
        content={
            "success": False,
            "error": "UPLOAD_ALREADY_COMPLETED",
            "message": "Upload has already been completed.",
        },
    )
"""