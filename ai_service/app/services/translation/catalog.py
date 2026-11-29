"""Language catalog and code mapping between LingoCast application codes and IndicTrans2 identifiers."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class LanguageMetadata:
    name: str
    native_name: str
    app_code: str
    indictrans2_code: str
    script: str


# The 12 approved initial languages for LingoCast Milestone 2
SUPPORTED_LANGUAGES: dict[str, LanguageMetadata] = {
    "en": LanguageMetadata(
        name="English",
        native_name="English",
        app_code="en",
        indictrans2_code="eng_Latn",
        script="Latin",
    ),
    "hi": LanguageMetadata(
        name="Hindi",
        native_name="हिन्दी",
        app_code="hi",
        indictrans2_code="hin_Deva",
        script="Devanagari",
    ),
    "bn": LanguageMetadata(
        name="Bengali",
        native_name="বাংলা",
        app_code="bn",
        indictrans2_code="ben_Beng",
        script="Bengali",
    ),
    "mr": LanguageMetadata(
        name="Marathi",
        native_name="मराठी",
        app_code="mr",
        indictrans2_code="mar_Deva",
        script="Devanagari",
    ),
    "te": LanguageMetadata(
        name="Telugu",
        native_name="తెలుగు",
        app_code="te",
        indictrans2_code="tel_Telu",
        script="Telugu",
    ),
    "ta": LanguageMetadata(
        name="Tamil",
        native_name="தமிழ்",
        app_code="ta",
        indictrans2_code="tam_Taml",
        script="Tamil",
    ),
    "kn": LanguageMetadata(
        name="Kannada",
        native_name="ಕನ್ನಡ",
        app_code="kn",
        indictrans2_code="kan_Knda",
        script="Kannada",
    ),
    "ml": LanguageMetadata(
        name="Malayalam",
        native_name="മലയാളം",
        app_code="ml",
        indictrans2_code="mal_Mlym",
        script="Malayalam",
    ),
    "gu": LanguageMetadata(
        name="Gujarati",
        native_name="ગુજરાતી",
        app_code="gu",
        indictrans2_code="guj_Gujr",
        script="Gujarati",
    ),
    "pa": LanguageMetadata(
        name="Punjabi",
        native_name="ਪੰਜਾਬੀ",
        app_code="pa",
        indictrans2_code="pan_Guru",
        script="Gurmukhi",
    ),
    "or": LanguageMetadata(
        name="Odia",
        native_name="ଓଡ଼ିଆ",
        app_code="or",
        indictrans2_code="ory_Orya",
        script="Odia",
    ),
    "as": LanguageMetadata(
        name="Assamese",
        native_name="অসমীয়া",
        app_code="as",
        indictrans2_code="asm_Beng",
        script="Bengali-Assamese",
    ),
    "ur": LanguageMetadata(
        name="Urdu",
        native_name="اردو",
        app_code="ur",
        indictrans2_code="urd_Arab",
        script="Arabic",
    ),
}

# Inverted mapping: IndicTrans2 code -> Application code
INDICTRANS2_TO_APP: dict[str, str] = {
    meta.indictrans2_code: code for code, meta in SUPPORTED_LANGUAGES.items()
}


def is_supported_language(code: str) -> bool:
    """Check if an application language code is supported."""
    return code.lower().strip() in SUPPORTED_LANGUAGES


def to_indictrans2_code(app_code: str) -> Optional[str]:
    """Map application language code (e.g. 'hi') to IndicTrans2 code (e.g. 'hin_Deva')."""
    meta = SUPPORTED_LANGUAGES.get(app_code.lower().strip())
    return meta.indictrans2_code if meta else None


def to_app_code(indictrans2_code: str) -> Optional[str]:
    """Map IndicTrans2 code (e.g. 'hin_Deva') to application language code (e.g. 'hi')."""
    return INDICTRANS2_TO_APP.get(indictrans2_code.strip())


def get_language_metadata(app_code: str) -> Optional[LanguageMetadata]:
    """Get metadata for an application language code."""
    return SUPPORTED_LANGUAGES.get(app_code.lower().strip())


def list_supported_languages() -> list[dict]:
    """List all supported languages with both application and IndicTrans2 codes."""
    return [
        {
            "name": meta.name,
            "native_name": meta.native_name,
            "app_code": meta.app_code,
            "indictrans2_code": meta.indictrans2_code,
            "script": meta.script,
        }
        for meta in SUPPORTED_LANGUAGES.values()
    ]


def validate_language_pair(source: str, target: str) -> tuple[bool, Optional[str]]:
    """Validate a translation pair between application language codes."""
    src = source.lower().strip()
    tgt = target.lower().strip()

    if not is_supported_language(src):
        return False, f"Source language '{source}' is not in the supported 12-language catalog."
    if not is_supported_language(tgt):
        return False, f"Target language '{target}' is not in the supported 12-language catalog."
    if src == tgt:
        return False, f"Source and target languages cannot be identical ('{source}')."

    return True, None

