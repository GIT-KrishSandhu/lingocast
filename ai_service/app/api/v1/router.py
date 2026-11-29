import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import verify_internal_service_token
from app.config import settings
from app.schemas.health import HealthResponse
from app.schemas.generation import ContentGenerationRequest, ContentGenerationResponse
from app.schemas.translation import TranslationRequest, TranslationResponse
from app.schemas.analysis import (
    SentimentAnalysisRequest,
    SentimentAnalysisResponse,
    PersonalizationRequest,
    PersonalizationResponse,
)
from app.schemas.compliance import (
    ComplianceValidationRequest,
    ComplianceValidationResponse,
)
from app.services.sentiment_engine import SentimentEngine
from app.services.compliance_engine import ComplianceEngine
from app.services.gemini_client import (
    GeminiClient,
    GeminiConfigurationError,
    GeminiProviderError,
)
from app.services.translation import get_translation_provider
from app.services.translation.catalog import list_supported_languages
from app.services.translation.cost_guard import (
    cost_guard,
    CostProtectionError,
)
from app.services.translation.google_cloud import (
    GoogleCloudTranslationConfigurationError,
    GoogleCloudTranslationProviderError,
)

logger = logging.getLogger("lingocast.ai_service.api.v1")
router = APIRouter(prefix="/api/v1", tags=["AI Engine"])


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def get_health():
    """Health check endpoint providing service status and AI configuration overview."""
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


@router.get("/languages", tags=["Languages"])
async def get_languages():
    """List the supported languages (12 original + Urdu) and their IndicTrans2 code mappings."""
    langs = list_supported_languages()
    return {
        "count": len(langs),
        "languages": langs,
    }


@router.get("/translation/metrics", tags=["Translation"])
async def get_translation_metrics(
    _token: str = Depends(verify_internal_service_token),
):
    """
    Get current translation usage metrics, character counts, and cost estimates.
    Protected by internal service authentication.
    """
    return cost_guard.get_metrics()


@router.post(
    "/generate/content",
    response_model=ContentGenerationResponse,
    status_code=status.HTTP_200_OK,
    tags=["Content Generation"],
)
async def generate_campaign_content(
    request: ContentGenerationRequest,
    _token: str = Depends(verify_internal_service_token),
):
    """
    Generate public awareness and communication campaign content using Google Gemini.
    Protected by internal service authentication.
    """
    client = GeminiClient()

    try:
        response = await client.generate_content(request)
        return response
    except GeminiConfigurationError as exc:
        logger.warning("Generation request received but Gemini is not configured: %s", str(exc))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "GEMINI_NOT_CONFIGURED",
                "message": (
                    "Gemini API key is not configured. Please supply GEMINI_API_KEY "
                    "in the ai_service environment configuration."
                ),
            },
        )
    except GeminiProviderError as exc:
        logger.error("Gemini provider error: %s", exc.message)
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "code": exc.error_type,
                "message": exc.message,
            },
        )
    except Exception as exc:
        logger.exception("Unexpected error during content generation: %s", str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_PROCESSING_ERROR",
                "message": "An unexpected error occurred while processing the generation request.",
            },
        )


@router.post(
    "/translate",
    response_model=TranslationResponse,
    status_code=status.HTTP_200_OK,
    tags=["Translation"],
)
async def translate_content(
    request: TranslationRequest,
    _token: str = Depends(verify_internal_service_token),
):
    """
    Translate text across supported languages using the active translation provider.
    Protected by internal service authentication and layered cost safeguards.
    """
    provider = get_translation_provider()

    try:
        response = await provider.translate(request)
        return response
    except CostProtectionError as exc:
        logger.warning("Cost protection threshold triggered: %s", exc.message)
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "code": exc.code,
                "message": exc.message,
            },
        )
    except GoogleCloudTranslationConfigurationError as exc:
        logger.warning("Google Cloud Translation configuration error: %s", str(exc))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "GOOGLE_TRANSLATION_NOT_CONFIGURED",
                "message": str(exc),
            },
        )
    except GoogleCloudTranslationProviderError as exc:
        logger.error("Google Cloud Translation provider error: %s", exc.message)
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "code": exc.error_type,
                "message": exc.message,
            },
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_LANGUAGE_PAIR",
                "message": str(exc),
            },
        )
    except Exception as exc:
        logger.exception("Translation error: %s", str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "TRANSLATION_ERROR",
                "message": f"Translation failed: {str(exc)}",
            },
        )


@router.post(
    "/analyze/sentiment-tone",
    response_model=SentimentAnalysisResponse,
    status_code=status.HTTP_200_OK,
    tags=["Sentiment & Tone"],
)
async def analyze_sentiment_and_tone(
    request: SentimentAnalysisRequest,
    _token: str = Depends(verify_internal_service_token),
):
    """
    Analyze text sentiment, detected tone, linguistic reading ease, and generate
    actionable tone improvement recommendations.
    """
    return SentimentEngine.analyze_sentiment_and_tone(request)


@router.post(
    "/generate/personalized",
    response_model=PersonalizationResponse,
    status_code=status.HTTP_200_OK,
    tags=["Audience Personalization"],
)
async def generate_personalized_content(
    request: PersonalizationRequest,
    _token: str = Depends(verify_internal_service_token),
):
    """
    Generate an audience demographic-tailored message variant from base campaign content.
    """
    return SentimentEngine.personalize_content(request)


@router.post(
    "/validate/compliance",
    response_model=ComplianceValidationResponse,
    status_code=status.HTTP_200_OK,
    tags=["Quality & Compliance"],
)
async def validate_content_compliance(
    request: ComplianceValidationRequest,
    _token: str = Depends(verify_internal_service_token),
):
    """
    Evaluate message quality, channel length constraints, public safety guidelines,
    and non-partisan civic communication standards. Returns explainable AI advisory verdict.
    """
    return ComplianceEngine.validate_content(request)

