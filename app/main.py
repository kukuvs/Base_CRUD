from fastapi import FastAPI

from app.api.departments import router as departments_router


def create_application() -> FastAPI:
    application = FastAPI(title="Base CRUD")
    application.include_router(departments_router)
    return application


app = create_application()
