"""
AI Carbon Footprint Manager — FastAPI Application
GHG Protocol compliant · Scope 1, 2, 3 · Multi-API integration
"""

from contextlib import asynccontextmanager
import logging

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

load_dotenv(override=False)

from src.database.models import create_tables  # noqa: E402
from src.api.routes import (  # noqa: E402
    agent,
    auth,
    calculate,
    companies,
    decarbonization,
    integrations,
    reports,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🌱 Starting AI Carbon Footprint Manager...")
    create_tables()
    logger.info("✅ Database tables ready")
    yield
    logger.info("🛑 Shutting down")


app = FastAPI(
    title="AI Carbon Footprint Manager",
    description=(
        "GHG Protocol compliant carbon footprint calculator. "
        "Scopes 1, 2, 3 · ReACT agents · Multi-provider APIs."
    ),
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── Middleware ───────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(calculate.router,        prefix="/api/v1/calculate",        tags=["Carbon Calculator"])
app.include_router(companies.router,        prefix="/api/v1/companies",         tags=["Companies"])
app.include_router(reports.router,          prefix="/api/v1/reports",           tags=["Reports"])
app.include_router(integrations.router,     prefix="/api/v1/integrations",      tags=["External APIs"])
app.include_router(decarbonization.router,  prefix="/api/v1/decarbonization",   tags=["Decarbonization"])
app.include_router(agent.router,            prefix="/api/v1/agent",             tags=["AI Agent"])
app.include_router(auth.router,             prefix="/api/v1/auth",              tags=["Auth"])


# ─── Health & Root ────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "AI Carbon Footprint Manager",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Health"])
async def health_check():
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "database": "connected",
            "methodology": "GHG Protocol Corporate Standard",
        },
    )


@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    return JSONResponse(status_code=422, content={"error": str(exc)})


@app.exception_handler(Exception)
async def generic_error_handler(request, exc):
    logger.error(f"Unhandled error: {exc}")
    return JSONResponse(status_code=500, content={"error": "Internal server error"})
