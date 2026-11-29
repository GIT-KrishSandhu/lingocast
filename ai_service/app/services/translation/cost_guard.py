import datetime
import logging
from threading import Lock
from typing import Optional
from app.config import settings

logger = logging.getLogger("lingocast.ai_service.cost_guard")


class CostProtectionError(Exception):
    """Base exception for translation cost control and quota violations."""
    def __init__(self, message: str, code: str, status_code: int = 403):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class TranslationDisabledError(CostProtectionError):
    """Raised when translation is called but TRANSLATION_ENABLED is False."""
    def __init__(self, message: str = "Live translation is currently disabled to prevent unexpected expenditure."):
        super().__init__(message, code="TRANSLATION_DISABLED", status_code=403)


class RequestSizeLimitExceededError(CostProtectionError):
    """Raised when a single request character count exceeds TRANSLATION_MAX_CHARS_PER_REQUEST."""
    def __init__(self, chars: int, max_allowed: int):
        super().__init__(
            f"Request text length ({chars} characters, including whitespace) exceeds the maximum allowed limit of {max_allowed} characters.",
            code="REQUEST_CHARACTER_LIMIT_EXCEEDED",
            status_code=400,
        )


class DailyLimitExceededError(CostProtectionError):
    """Raised when daily cumulative billable characters exceed TRANSLATION_MAX_DAILY_CHARS."""
    def __init__(self, current: int, requested: int, limit: int):
        super().__init__(
            f"Daily translation quota exceeded. Current used: {current}, requested: {requested}, daily limit: {limit} characters.",
            code="DAILY_LIMIT_EXCEEDED",
            status_code=429,
        )


class MonthlyLimitExceededError(CostProtectionError):
    """Raised when monthly cumulative billable characters exceed TRANSLATION_MAX_MONTHLY_CHARS."""
    def __init__(self, current: int, requested: int, limit: int):
        super().__init__(
            f"Monthly translation quota exceeded. Current used: {current}, requested: {requested}, monthly limit: {limit} characters.",
            code="MONTHLY_LIMIT_EXCEEDED",
            status_code=429,
        )


class TargetLanguageLimitExceededError(CostProtectionError):
    """Raised when number of target languages exceeds TRANSLATION_MAX_TARGET_LANGUAGES."""
    def __init__(self, requested: int, limit: int):
        super().__init__(
            f"Requested target language count ({requested}) exceeds the maximum allowed limit of {limit} languages per campaign.",
            code="TARGET_LANGUAGE_LIMIT_EXCEEDED",
            status_code=400,
        )


class CostGuard:
    """
    Cost Protection and Concurrency-Safe Character Accounting Engine.
    Accurately measures character volume (including whitespace per Google Cloud billing rules),
    enforces daily, monthly, and per-request limits, and records estimated expenditure.
    """

    GOOGLE_NMT_PRICE_PER_MILLION_USD = 20.0  # $20 per 1M characters

    def __init__(self):
        self._lock = Lock()
        self._current_day = datetime.datetime.now(datetime.timezone.utc).date()
        self._current_month = self._current_day.month
        self._current_year = self._current_day.year

        self._daily_chars_used = 0
        self._monthly_chars_used = 0
        self._total_chars_used = 0

    @staticmethod
    def count_characters(text: str) -> int:
        """
        Count exact character volume.
        CRITICAL: Google Cloud Translation counts all unicode characters including whitespace.
        """
        return len(text)

    @classmethod
    def calculate_billable_volume(cls, text: str, target_languages_count: int = 1) -> int:
        """Calculate total expected billable character volume across all target languages."""
        chars = cls.count_characters(text)
        return chars * max(1, target_languages_count)

    @classmethod
    def estimate_cost_usd(cls, billable_chars: int) -> float:
        """Estimate expenditure in USD for a given volume of billable characters."""
        return (billable_chars / 1_000_000.0) * cls.GOOGLE_NMT_PRICE_PER_MILLION_USD

    def _rollover_check_locked(self, now_utc: datetime.datetime) -> None:
        """Reset daily and monthly counters when date transitions occur."""
        today = now_utc.date()
        if today != self._current_day:
            self._current_day = today
            self._daily_chars_used = 0
            logger.info("CostGuard daily translation character counter reset.")

        if today.month != self._current_month or today.year != self._current_year:
            self._current_month = today.month
            self._current_year = today.year
            self._monthly_chars_used = 0
            logger.info("CostGuard monthly translation character counter reset.")

    def check_request(self, text: str, target_languages_count: int = 1) -> int:
        """
        Pre-flight cost check: verifies character length, target language count,
        and daily/monthly quotas. Returns total billable characters expected.
        """
        if not settings.TRANSLATION_ENABLED:
            raise TranslationDisabledError(
                "Live translation is currently disabled to prevent unexpected expenditure. "
                "Configure TRANSLATION_ENABLED=true in environment variables after approving limits."
            )

        if target_languages_count > settings.TRANSLATION_MAX_TARGET_LANGUAGES:
            raise TargetLanguageLimitExceededError(
                target_languages_count, settings.TRANSLATION_MAX_TARGET_LANGUAGES
            )

        char_count = self.count_characters(text)
        if char_count > settings.TRANSLATION_MAX_CHARS_PER_REQUEST:
            raise RequestSizeLimitExceededError(
                char_count, settings.TRANSLATION_MAX_CHARS_PER_REQUEST
            )

        total_billable = char_count * target_languages_count

        now_utc = datetime.datetime.now(datetime.timezone.utc)
        with self._lock:
            self._rollover_check_locked(now_utc)

            # Daily limit check
            if self._daily_chars_used + total_billable > settings.TRANSLATION_MAX_DAILY_CHARS:
                raise DailyLimitExceededError(
                    current=self._daily_chars_used,
                    requested=total_billable,
                    limit=settings.TRANSLATION_MAX_DAILY_CHARS,
                )

            # Monthly limit check
            if self._monthly_chars_used + total_billable > settings.TRANSLATION_MAX_MONTHLY_CHARS:
                raise MonthlyLimitExceededError(
                    current=self._monthly_chars_used,
                    requested=total_billable,
                    limit=settings.TRANSLATION_MAX_MONTHLY_CHARS,
                )

        return total_billable

    def record_usage(self, billable_chars: int) -> None:
        """Increment concurrency-safe cumulative usage after a successful billable API call."""
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        with self._lock:
            self._rollover_check_locked(now_utc)
            self._daily_chars_used += billable_chars
            self._monthly_chars_used += billable_chars
            self._total_chars_used += billable_chars
            logger.info(
                "Recorded %d billable translation characters. Daily: %d/%d, Monthly: %d/%d",
                billable_chars,
                self._daily_chars_used,
                settings.TRANSLATION_MAX_DAILY_CHARS,
                self._monthly_chars_used,
                settings.TRANSLATION_MAX_MONTHLY_CHARS,
            )

    def get_metrics(self) -> dict:
        """Return current cost protection metrics and usage statistics."""
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        with self._lock:
            self._rollover_check_locked(now_utc)
            daily_used = self._daily_chars_used
            monthly_used = self._monthly_chars_used
            total_used = self._total_chars_used

        return {
            "translation_enabled": settings.TRANSLATION_ENABLED,
            "characters_used_today": daily_used,
            "daily_character_limit": settings.TRANSLATION_MAX_DAILY_CHARS,
            "characters_used_this_month": monthly_used,
            "monthly_character_limit": settings.TRANSLATION_MAX_MONTHLY_CHARS,
            "total_characters_used": total_used,
            "estimated_monthly_cost_usd": round(self.estimate_cost_usd(monthly_used), 4),
            "max_characters_per_request": settings.TRANSLATION_MAX_CHARS_PER_REQUEST,
            "max_target_languages": settings.TRANSLATION_MAX_TARGET_LANGUAGES,
        }

    def reset_for_tests(self) -> None:
        """Reset counters for deterministic automated testing."""
        with self._lock:
            self._daily_chars_used = 0
            self._monthly_chars_used = 0
            self._total_chars_used = 0


# Global singleton instance
cost_guard = CostGuard()

