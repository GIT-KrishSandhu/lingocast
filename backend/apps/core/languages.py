"""Canonical 13-language catalog shared across LingoCast backend."""

from typing import Optional

SUPPORTED_LANGUAGES = [
    {"code": "en", "name": "English", "native": "English", "dir": "ltr"},
    {"code": "hi", "name": "Hindi", "native": "हिन्दी", "dir": "ltr"},
    {"code": "bn", "name": "Bengali", "native": "বাংলা", "dir": "ltr"},
    {"code": "mr", "name": "Marathi", "native": "मराठी", "dir": "ltr"},
    {"code": "te", "name": "Telugu", "native": "తెలుగు", "dir": "ltr"},
    {"code": "ta", "name": "Tamil", "native": "தமிழ்", "dir": "ltr"},
    {"code": "kn", "name": "Kannada", "native": "ಕನ್ನಡ", "dir": "ltr"},
    {"code": "ml", "name": "Malayalam", "native": "മലയാളം", "dir": "ltr"},
    {"code": "gu", "name": "Gujarati", "native": "ગુજરાતી", "dir": "ltr"},
    {"code": "pa", "name": "Punjabi", "native": "ਪੰਜਾਬੀ", "dir": "ltr"},
    {"code": "or", "name": "Odia", "native": "ଓଡ଼ିଆ", "dir": "ltr"},
    {"code": "as", "name": "Assamese", "native": "অসমীয়া", "dir": "ltr"},
    {"code": "ur", "name": "Urdu", "native": "اردو", "dir": "rtl"},
]

_BY_CODE = {item["code"]: item for item in SUPPORTED_LANGUAGES}
_BY_NAME_LOWER = {item["name"].lower(): item for item in SUPPORTED_LANGUAGES}
_BY_NATIVE = {item["native"]: item for item in SUPPORTED_LANGUAGES}

# Common spelling aliases
_ALIASES = {
    "oriya": "or",
}


def normalize_language_code(value: Optional[str]) -> Optional[str]:
    """
    Normalize a language code ('ur', 'en') or display/native name ('Urdu', 'اردو')
    to its canonical 2-letter code, or return None if unsupported.
    """
    if not value or not isinstance(value, str):
        return None
    cleaned = value.strip()
    lower = cleaned.lower()

    if lower in _BY_CODE:
        return lower
    if lower in _BY_NAME_LOWER:
        return _BY_NAME_LOWER[lower]["code"]
    if cleaned in _BY_NATIVE:
        return _BY_NATIVE[cleaned]["code"]
    if lower in _ALIASES:
        return _ALIASES[lower]
    return None


def is_supported_language(value: Optional[str]) -> bool:
    return normalize_language_code(value) is not None


def get_language_display_name(value: Optional[str], fallback: str = "English") -> str:
    code = normalize_language_code(value)
    if code and code in _BY_CODE:
        return _BY_CODE[code]["name"]
    return fallback


def get_language_metadata(value: Optional[str]) -> Optional[dict]:
    code = normalize_language_code(value)
    return _BY_CODE.get(code) if code else None

