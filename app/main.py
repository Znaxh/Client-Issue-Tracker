from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routers.analytics import router as analytics_router
from app.api.routers.clients import router as clients_router
from app.api.routers.health import router as health_router
from app.api.routers.tickets import router as tickets_router
from app.api.routers.users import router as users_router
from app.core.errors import DomainError
from app.core.logging import configure_logging
from app.models import register_all_models

register_all_models()
configure_logging()

app = FastAPI(title="Client Issue Tracker API", version="0.1.0")
app.include_router(health_router)
app.include_router(clients_router)
app.include_router(users_router)
app.include_router(tickets_router)
app.include_router(analytics_router)


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "code": exc.code},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "code": "internal_error"},
    )
