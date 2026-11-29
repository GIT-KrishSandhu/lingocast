from abc import ABC, abstractmethod
from typing import Optional
from app.schemas.translation import TranslationRequest, TranslationResponse


class TranslationProviderInterface(ABC):
    """
    Abstract contract for translation providers.
    Enables future substitution (e.g., IndicTrans2 -> Google Cloud Translation)
    without rewriting application or orchestration logic.
    """

    @abstractmethod
    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        """Translate source text from source language to target language."""
        pass

    @abstractmethod
    def get_supported_languages(self) -> list[str]:
        """Return list of supported application language codes."""
        pass

    @abstractmethod
    def validate_language_pair(self, source_lang: str, target_lang: str) -> tuple[bool, Optional[str]]:
        """Validate if the given language pair is supported by this provider."""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique provider identifier."""
        pass

