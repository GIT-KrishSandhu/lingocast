import re
import html

ALLOWED_PLACEHOLDERS = {
    'recipient_name': 'Full name of the targeted recipient or contact',
    'organization_name': 'Official name of the sending organization',
    'campaign_title': 'Title of the awareness or outreach initiative',
    'preferred_language': 'Preferred regional or primary language',
    'state': 'Recipient geographical state',
    'city': 'Recipient geographical city or locality',
    'date': 'Current transmission or announcement date',
    'contact_info': 'Official contact email or helpline phone number',
}

PLACEHOLDER_REGEX = re.compile(r'\{\{\s*([a-zA-Z0-9_]+)\s*\}\}')
MALFORMED_REGEX = re.compile(r'\{\{[^}]*\}\}')


def extract_placeholders(text: str) -> list[str]:
    if not text:
        return []
    return sorted(list(set(PLACEHOLDER_REGEX.findall(text))))


def validate_template_placeholders(text: str) -> list[str]:
    """
    Validates that all placeholders in text match the whitelisted syntax and names.
    Returns list of invalid placeholder tokens.
    """
    if not text:
        return []

    all_raw_tags = MALFORMED_REGEX.findall(text)
    invalid_tokens = []

    for tag in all_raw_tags:
        match = PLACEHOLDER_REGEX.match(tag)
        if not match:
            invalid_tokens.append(tag)
        else:
            token = match.group(1)
            if token not in ALLOWED_PLACEHOLDERS:
                invalid_tokens.append(token)

    return invalid_tokens


def safe_render_template(text: str, context: dict, escape_html: bool = False) -> str:
    """
    Safely substitutes allowed placeholders with context values.
    Escapes HTML entities if escape_html is True.
    """
    if not text:
        return ""

    def replacer(match):
        token = match.group(1)
        if token in ALLOWED_PLACEHOLDERS:
            val = context.get(token, f"[{token}]")
            val_str = str(val)
            return html.escape(val_str) if escape_html else val_str
        return match.group(0)

    return PLACEHOLDER_REGEX.sub(replacer, text)

