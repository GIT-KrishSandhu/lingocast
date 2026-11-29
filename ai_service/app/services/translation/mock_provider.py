from typing import Optional
from app.schemas.translation import TranslationRequest, TranslationResponse
from app.services.translation.base import TranslationProviderInterface
from app.services.translation.catalog import (
    SUPPORTED_LANGUAGES,
    is_supported_language,
    validate_language_pair,
    to_indictrans2_code,
)


class MockTranslationProvider(TranslationProviderInterface):
    """
    Deterministic mock translation provider for development, integration testing,
    and fallback operation when heavyweight models are not yet deployed.
    """

    @property
    def provider_name(self) -> str:
        return "mock"

    def get_supported_languages(self) -> list[str]:
        return list(SUPPORTED_LANGUAGES.keys())

    def validate_language_pair(self, source_lang: str, target_lang: str) -> tuple[bool, Optional[str]]:
        return validate_language_pair(source_lang, target_lang)

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        is_valid, error = self.validate_language_pair(request.source_language, request.target_language)
        if not is_valid:
            raise ValueError(error)

        src_indic = to_indictrans2_code(request.source_language)
        tgt_indic = to_indictrans2_code(request.target_language)

        # Deterministic simulation of translated content
        mock_translated = f"[{request.target_language.upper()}] {request.text}"

        return TranslationResponse(
            original_text=request.text,
            translated_text=mock_translated,
            source_language=request.source_language,
            target_language=request.target_language,
            provider=self.provider_name,
            metadata={
                "is_mock": True,
                "source_indictrans2_code": src_indic,
                "target_indictrans2_code": tgt_indic,
                "domain": request.domain,
            },
        )

