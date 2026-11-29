import logging
from typing import Optional
from app.schemas.translation import TranslationRequest, TranslationResponse
from app.services.translation.base import TranslationProviderInterface
from app.services.translation.catalog import (
    SUPPORTED_LANGUAGES,
    validate_language_pair,
    to_indictrans2_code,
)

logger = logging.getLogger("lingocast.ai_service.indictrans2")


class IndicTrans2Adapter(TranslationProviderInterface):
    """
    Adapter for AI4Bharat IndicTrans2 self-hosted neural machine translation.
    Conforms to TranslationProviderInterface to ensure full provider independence.

    Note: In accordance with Task 01 guidelines, large model checkpoints (~4-5GB)
    are NOT downloaded until the feasibility assessment is explicitly approved by the project owner.
    """

    def __init__(
        self,
        model_dir: str = "/app/models/indictrans2",
        device: str = "cpu",
        compute_type: str = "int8",
    ):
        self.model_dir = model_dir
        self.device = device
        self.compute_type = compute_type
        self._is_model_loaded = False

    @property
    def provider_name(self) -> str:
        return "indictrans2"

    def get_supported_languages(self) -> list[str]:
        return list(SUPPORTED_LANGUAGES.keys())

    def validate_language_pair(self, source_lang: str, target_lang: str) -> tuple[bool, Optional[str]]:
        return validate_language_pair(source_lang, target_lang)

    @property
    def is_ready(self) -> bool:
        """Returns True if IndicTrans2 weights and tokenizer are loaded in memory."""
        return self._is_model_loaded

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        is_valid, error = self.validate_language_pair(request.source_language, request.target_language)
        if not is_valid:
            raise ValueError(error)

        src_indic = to_indictrans2_code(request.source_language)
        tgt_indic = to_indictrans2_code(request.target_language)

        if not self._is_model_loaded:
            logger.warning(
                "IndicTrans2 model weights not loaded. Feasibility review pending. "
                "Returning structured preview translation."
            )
            # Safe dry-run response without crashing
            return TranslationResponse(
                original_text=request.text,
                translated_text=f"[{tgt_indic}] {request.text}",
                source_language=request.source_language,
                target_language=request.target_language,
                provider=self.provider_name,
                metadata={
                    "status": "dry_run_pending_model_download",
                    "source_indictrans2_code": src_indic,
                    "target_indictrans2_code": tgt_indic,
                    "device": self.device,
                    "compute_type": self.compute_type,
                },
            )

        # Real inference code executes here when checkpoints are deployed
        raise NotImplementedError("IndicTrans2 checkpoints not yet loaded.")

