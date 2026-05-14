from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse

from app.api.departments import router as departments_router
from app.services.exceptions import ApplicationError


def create_application() -> FastAPI:
    application = FastAPI(title="Base CRUD")
    application.add_exception_handler(ApplicationError, application_error_handler)
    application.include_router(departments_router)
    return application


async def application_error_handler(
    _: Request,
    exc: ApplicationError,
) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


app = create_application()
