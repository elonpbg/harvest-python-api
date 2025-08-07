"""
Harvest AI Candidate Scorer - FastAPI Backend

High-performance API server for AI-powered candidate screening and scoring.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import sys
from contextlib import asynccontextmanager

from config.settings import settings
from routers import candidates, jobs, scoring, processing, health
from utils.logging import setup_logging
from utils.exceptions import add_exception_handlers


# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    logger.info(f"Starting Harvest FastAPI Backend v1.0.0")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Log level: {settings.log_level}")
    
    # Validate required environment variables
    if not settings.greenhouse_api_key:
        logger.error("GREENHOUSE_API_KEY is required")
        sys.exit(1)
    
    if not settings.openai_api_key:
        logger.error("OPENAI_API_KEY is required")
        sys.exit(1)
    
    logger.info("✅ All required environment variables are set")
    logger.info(f"🚀 Server starting on {settings.host}:{settings.port}")
    
    yield
    
    logger.info("Shutting down Harvest FastAPI Backend")


# Create FastAPI application
app = FastAPI(
    title="Harvest AI Candidate Scorer",
    description="High-performance API for AI-powered candidate screening and scoring from Greenhouse ATS",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Add CORS middleware - Parse origins if provided as string in production
cors_origins = settings.cors_origins
if isinstance(cors_origins, str):
    cors_origins = [origin.strip() for origin in cors_origins.split(',')]

# Add specific production origins if in production
if settings.is_production:
    production_origins = [
        "https://pbg-autopilot-app.azurewebsites.net",
        "https://*.azurewebsites.net"
    ]
    # Merge with configured origins
    cors_origins = list(set(cors_origins + production_origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Add exception handlers
add_exception_handlers(app)

# Include routers
app.include_router(health.router, prefix="/health", tags=["Health"])
app.include_router(candidates.router, prefix="/candidates", tags=["Candidates"])
app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
app.include_router(scoring.router, prefix="/scoring", tags=["Scoring"])
app.include_router(processing.router, prefix="/processing", tags=["Processing"])


@app.get("/")
async def root():
    """API root endpoint - returns server status and information"""
    return {
        "name": "Harvest AI Candidate Scorer API",
        "version": "1.0.0",
        "status": "healthy",
        "environment": settings.environment,
        "docs_url": "/docs",
        "endpoints": {
            "health": "/health",
            "candidates": "/candidates",
            "jobs": "/jobs", 
            "scoring": "/scoring/score-applications",
            "processing": "/processing/manual"
        }
    }


@app.get("/api-info")
async def api_info():
    """Extended API information for debugging"""
    return {
        "server": {
            "name": "Harvest FastAPI Backend",
            "version": "1.0.0",
            "python_version": sys.version,
            "environment": settings.environment,
        },
        "configuration": {
            "cors_origins": settings.cors_origins,
            "log_level": settings.log_level,
            "default_job_id": settings.default_job_id,
            "default_candidates_to_advance": settings.default_candidates_to_advance,
            "dry_run_mode": settings.dry_run_mode,
        },
        "integrations": {
            "greenhouse_configured": bool(settings.greenhouse_api_key),
            "openai_configured": bool(settings.openai_api_key),
            "cosmos_configured": bool(settings.cosmos_endpoint and settings.cosmos_key),
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    # Run the server
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower(),
    )