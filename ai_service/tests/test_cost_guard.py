import pytest
from app.config import settings
from app.services.translation.cost_guard import (
    CostGuard,
    TranslationDisabledError,
    RequestSizeLimitExceededError,
    DailyLimitExceededError,
    MonthlyLimitExceededError,
    TargetLanguageLimitExceededError,
)


@pytest.fixture(autouse=True)
def reset_guard():
    guard = CostGuard()
    guard.reset_for_tests()
    return guard


def test_character_counting_includes_whitespace():
    """Google Cloud Translation bills for all unicode characters including whitespace."""
    text_with_spaces = "Hello World! This is LingoCast public communication."
    assert CostGuard.count_characters(text_with_spaces) == len(text_with_spaces)
    assert CostGuard.count_characters("   \n\t  ") == 7


def test_billable_volume_calculation():
    """Calculate total expected volume across multiple target languages."""
    text = "Important health announcement."
    chars = len(text)
    targets = ["hi", "bn", "mr", "ta"]
    expected_billable = chars * len(targets)
    assert CostGuard.calculate_billable_volume(text, len(targets)) == expected_billable


def test_translation_disabled_by_default_rejects(monkeypatch):
    """When TRANSLATION_ENABLED is False, check_request must raise TranslationDisabledError."""
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", False)
    guard = CostGuard()

    with pytest.raises(TranslationDisabledError) as exc_info:
        guard.check_request("Sample text to translate", target_languages_count=1)

    assert "currently disabled" in exc_info.value.message
    assert exc_info.value.code == "TRANSLATION_DISABLED"
    assert exc_info.value.status_code == 403


def test_request_size_limit_exceeded(monkeypatch):
    """Text exceeding TRANSLATION_MAX_CHARS_PER_REQUEST must raise RequestSizeLimitExceededError."""
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(settings, "TRANSLATION_MAX_CHARS_PER_REQUEST", 50)
    guard = CostGuard()

    long_text = "A" * 51
    with pytest.raises(RequestSizeLimitExceededError) as exc_info:
        guard.check_request(long_text, target_languages_count=1)

    assert exc_info.value.code == "REQUEST_CHARACTER_LIMIT_EXCEEDED"
    assert exc_info.value.status_code == 400


def test_target_language_limit_exceeded(monkeypatch):
    """Target languages count exceeding limit must raise TargetLanguageLimitExceededError."""
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(settings, "TRANSLATION_MAX_TARGET_LANGUAGES", 5)
    guard = CostGuard()

    with pytest.raises(TargetLanguageLimitExceededError) as exc_info:
        guard.check_request("Short message", target_languages_count=6)

    assert exc_info.value.code == "TARGET_LANGUAGE_LIMIT_EXCEEDED"
    assert exc_info.value.status_code == 400


def test_daily_limit_enforcement(monkeypatch):
    """Exceeding TRANSLATION_MAX_DAILY_CHARS must raise DailyLimitExceededError."""
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(settings, "TRANSLATION_MAX_CHARS_PER_REQUEST", 1000)
    monkeypatch.setattr(settings, "TRANSLATION_MAX_DAILY_CHARS", 100)
    guard = CostGuard()

    # First request of 80 chars should pass
    billable = guard.check_request("A" * 80, target_languages_count=1)
    assert billable == 80
    guard.record_usage(80)

    # Next request of 30 chars should violate daily limit (80 + 30 = 110 > 100)
    with pytest.raises(DailyLimitExceededError) as exc_info:
        guard.check_request("B" * 30, target_languages_count=1)

    assert exc_info.value.code == "DAILY_LIMIT_EXCEEDED"
    assert exc_info.value.status_code == 429


def test_monthly_limit_enforcement(monkeypatch):
    """Exceeding TRANSLATION_MAX_MONTHLY_CHARS must raise MonthlyLimitExceededError."""
    monkeypatch.setattr(settings, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(settings, "TRANSLATION_MAX_CHARS_PER_REQUEST", 1000)
    monkeypatch.setattr(settings, "TRANSLATION_MAX_DAILY_CHARS", 50000)
    monkeypatch.setattr(settings, "TRANSLATION_MAX_MONTHLY_CHARS", 200)
    guard = CostGuard()

    guard.record_usage(150)

    with pytest.raises(MonthlyLimitExceededError) as exc_info:
        guard.check_request("A" * 60, target_languages_count=1)

    assert exc_info.value.code == "MONTHLY_LIMIT_EXCEEDED"
    assert exc_info.value.status_code == 429


def test_cost_estimation():
    """Cost estimation is based on $20 per 1M characters."""
    assert CostGuard.estimate_cost_usd(1_000_000) == 20.0
    assert CostGuard.estimate_cost_usd(500_000) == 10.0
    assert CostGuard.estimate_cost_usd(50_000) == 1.0

