import logging
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.router import router as api_v1_router
from app.config import settings
from app.schemas.health import HealthResponse
from app.services.translation.cost_guard import cost_guard

# Configure basic logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("lingocast.ai_service")

# Initialize FastAPI application
app = FastAPI(
    title="LingoCast AI Processing Service",
    description=(
        "Dedicated stateless microservice for LLM content generation (Google Gemini gemini-3.8-flash) "
        "and multilingual translation (Google Cloud Translation NMT & AI4Bharat IndicTrans2 engine integration). "
        "Equipped with strict cost protection, caching, deduplication, and budget caps."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(api_v1_router)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def root_health():
    """Root health check endpoint."""
    return HealthResponse(
        status="ok",
        service="lingocast-ai-service",
        version="1.0.0",
        environment=settings.ENVIRONMENT,
        gemini_configured=settings.is_gemini_configured,
        gemini_model=settings.GEMINI_MODEL,
        active_translation_provider=settings.ACTIVE_TRANSLATION_PROVIDER,
        google_translate_configured=settings.is_google_translate_configured,
        translation_enabled=settings.TRANSLATION_ENABLED,
        translation_metrics=cost_guard.get_metrics(),
    )


# Structured global exception handler
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server exception: %s", str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An internal server error occurred.",
        },
    )
