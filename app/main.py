from typing import cast

from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse

from app.api.departments import router as departments_router
from app.services.exceptions import ApplicationError


def create_application() -> FastAPI:
    """Build the FastAPI app.

    Sets routes and one shared error handler.
    """
    application = FastAPI(title="Base CRUD")
    application.add_exception_handler(ApplicationError, application_error_handler)
    application.include_router(departments_router)
    return application


async def application_error_handler(
    _: Request,
    exc: Exception,
) -> JSONResponse:
    """Turn app errors into JSON.

    Args:
        _: Current request object.
        exc: Raised app error.

    Returns:
        JSON response with status code and detail text.
    """
    application_error = cast(ApplicationError, exc)
    return JSONResponse(
        status_code=application_error.status_code,
        content={"detail": application_error.detail},
    )


app = create_application()
