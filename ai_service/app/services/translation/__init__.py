from app.config import settings
from app.services.translation.base import TranslationProviderInterface
from app.services.translation.mock_provider import MockTranslationProvider
from app.services.translation.indictrans2 import IndicTrans2Adapter
from app.services.translation.google_cloud import GoogleCloudTranslationProvider


def get_translation_provider(provider_name: str = None) -> TranslationProviderInterface:
    """Factory function to get the configured translation provider."""
    provider = (provider_name or settings.ACTIVE_TRANSLATION_PROVIDER).lower().strip()

    if provider == "google_cloud":
        return GoogleCloudTranslationProvider(
            project_id=settings.GOOGLE_CLOUD_PROJECT_ID,
            location=settings.GOOGLE_CLOUD_TRANSLATION_LOCATION,
            model=settings.GOOGLE_CLOUD_TRANSLATION_MODEL,
            timeout_seconds=settings.GOOGLE_CLOUD_TRANSLATION_TIMEOUT_SECONDS,
        )
    if provider == "indictrans2":
        return IndicTrans2Adapter(
            model_dir=settings.INDICTRANS2_MODEL_DIR,
            device=settings.INDICTRANS2_DEVICE,
            compute_type=settings.INDICTRANS2_COMPUTE_TYPE,
        )
    # Default to mock provider
    return MockTranslationProvider()


__all__ = [
    "TranslationProviderInterface",
    "MockTranslationProvider",
    "IndicTrans2Adapter",
    "GoogleCloudTranslationProvider",
    "get_translation_provider",
]
