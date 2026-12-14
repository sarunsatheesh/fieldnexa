from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import logging
from uuid import uuid4
from pymongo.errors import PyMongoError

logger = logging.getLogger("uvicorn.error")

from .config import settings
from .database import connect_db, close_db, get_db, get_db_mode
from .utils.cloudinary_helper import configure_cloudinary
from .utils.attendance_auto_logout import auto_checkout_loop
from .utils.job_reminders import job_reminder_loop, logout_reminder_loop
from .routers import auth, users, staff, customers, jobs, updates, billing, attendance, lookups, dashboard, export, inventory, notifications, leaves, tasks, companies, super_admin, public


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    tasks = []
    try:
        configure_cloudinary()
        if settings.ENVIRONMENT != "test":
            tasks = [asyncio.create_task(logout_reminder_loop(get_db())),
                     asyncio.create_task(job_reminder_loop(get_db())),
                     asyncio.create_task(auto_checkout_loop(get_db()))]
        yield
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await close_db()


app = FastAPI(
    title="FieldNexa API",
    description="FieldNexa Multi-Tenant SaaS FSM System",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if settings.ENVIRONMENT == "production" else "/docs",
    redoc_url=None if settings.ENVIRONMENT == "production" else "/redoc",
    openapi_url=None if settings.ENVIRONMENT == "production" else "/openapi.json",
)

import os
app.state.limiter = Limiter(
    key_func=get_remote_address,
    enabled=(settings.ENVIRONMENT != "test" and "PYTEST_CURRENT_TEST" not in os.environ)
)
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Web-Session", "X-CSRF-Token"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception:
        if settings.ENVIRONMENT == "test":
            raise
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})
    response.headers["X-Request-ID"] = uuid4().hex
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), geolocation=(self)"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    if settings.ENVIRONMENT == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# Register routers
from .routers import amc, quotations, job_items, job_costs, inventory_receipts, inventory_controls, warranty_service
app.include_router(warranty_service.router)
app.include_router(inventory_controls.router)
app.include_router(inventory_receipts.router)
app.include_router(job_costs.router)
app.include_router(job_items.router)
app.include_router(amc.router)
app.include_router(quotations.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(staff.router)
app.include_router(customers.router)
app.include_router(jobs.router)
app.include_router(updates.router)
app.include_router(billing.router)
from .routers import technician_reports
app.include_router(technician_reports.router)
app.include_router(attendance.router)
app.include_router(lookups.router)
app.include_router(dashboard.router)
app.include_router(export.router)
app.include_router(inventory.router)
app.include_router(notifications.router)
app.include_router(leaves.router)
app.include_router(tasks.router)
app.include_router(companies.router)
app.include_router(super_admin.router)
app.include_router(public.router)


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "database_mode": get_db_mode(),
        "docs": "/docs",
    }


@app.get("/live")
async def live():
    return {"status": "alive"}


@app.get("/ready")
@app.get("/health")
async def health():
    if get_db_mode() == "mongo" and get_db() is not None:
        try:
            result = await asyncio.wait_for(get_db().command("ping"), timeout=2)
            if result.get("ok") == 1:
                return JSONResponse({"status": "healthy", "database_mode": "mongo"},
                                    headers={"Cache-Control": "no-store"})
        except (PyMongoError, asyncio.TimeoutError) as exc:
            logger.warning("event=database_ping_failed error=%s", type(exc).__name__)
    return JSONResponse({"status": "not_ready"}, status_code=503, headers={"Cache-Control": "no-store"})
