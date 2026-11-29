import hashlib
import time
import unicodedata
from threading import Lock
from typing import Optional
from app.config import settings
from app.schemas.translation import TranslationResponse


class TranslationCache:
    """
    In-memory translation cache with TTL and deterministic key normalization.
    Prevents repeated billable API requests for identical content.
    Cache key considers: normalized text, source_language, target_language, provider, model.
    """

    def __init__(self, ttl_seconds: Optional[int] = None, max_entries: Optional[int] = None):
        self.ttl_seconds = ttl_seconds or settings.TRANSLATION_CACHE_TTL_SECONDS
        self.max_entries = max_entries or settings.TRANSLATION_CACHE_MAX_ENTRIES
        self._cache: dict[str, tuple[float, TranslationResponse]] = {}
        self._lock = Lock()

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize Unicode text to canonical NFC form and strip surrounding whitespace."""
        return unicodedata.normalize("NFC", text).strip()

    def generate_cache_key(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        provider: str,
        model: str = "nmt",
    ) -> str:
        """
        Generate a collision-resistant deterministic cache key accounting for:
        normalized source text, source language, target language, provider, and model.
        """
        norm_text = self.normalize_text(text)
        src = source_lang.lower().strip()
        tgt = target_lang.lower().strip()
        prov = provider.lower().strip()
        mdl = model.lower().strip()

        raw_key = f"{prov}:{mdl}:{src}:{tgt}:{norm_text}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    def get(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        provider: str,
        model: str = "nmt",
    ) -> Optional[TranslationResponse]:
        """Retrieve cached translation if present and not expired."""
        cache_key = self.generate_cache_key(text, source_lang, target_lang, provider, model)
        now = time.time()

        with self._lock:
            entry = self._cache.get(cache_key)
            if not entry:
                return None

            timestamp, cached_response = entry
            # Check expiration
            if now - timestamp > self.ttl_seconds:
                del self._cache[cache_key]
                return None

            # Return a copy marked as cache hit
            response_copy = cached_response.model_copy(deep=True)
            response_copy.metadata["cache_hit"] = True
            response_copy.metadata["billable_characters"] = 0
            return response_copy

    def put(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        provider: str,
        response: TranslationResponse,
        model: str = "nmt",
    ) -> None:
        """Store translation response in cache with timestamp."""
        cache_key = self.generate_cache_key(text, source_lang, target_lang, provider, model)
        now = time.time()

        with self._lock:
            # Enforce max entries via simple prune if size exceeds limit
            if len(self._cache) >= self.max_entries:
                # Remove oldest entry
                oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k][0])
                del self._cache[oldest_key]

            self._cache[cache_key] = (now, response)

    def invalidate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        provider: str,
        model: str = "nmt",
    ) -> bool:
        """Invalidate a specific cached entry."""
        cache_key = self.generate_cache_key(text, source_lang, target_lang, provider, model)
        with self._lock:
            return bool(self._cache.pop(cache_key, None))

    def clear(self) -> None:
        """Clear the entire translation cache."""
        with self._lock:
            self._cache.clear()

    @property
    def size(self) -> int:
        """Return number of cached entries."""
        with self._lock:
            return len(self._cache)


# Global singleton instance
translation_cache = TranslationCache()

