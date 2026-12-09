import re
from typing import Optional
from apps.campaigns.utils import build_campaign_delivery_context
from apps.templates.placeholders import ALLOWED_PLACEHOLDERS

_E164_RE = re.compile(r'^\+[1-9]\d{7,14}$')
_TEMPLATE_NAME_RE = re.compile(r'^[a-z0-9_]{1,512}$')
_META_LANG_RE = re.compile(r'^[A-Za-z]{2,3}(?:_[A-Za-z0-9]{2,8})?$')


def normalize_e164_phone(raw_phone: Optional[str]) -> Optional[str]:
    """
    Normalize a phone number to strict E.164 format (+[1-9]<7-14 digits>).
    Returns None when missing or malformed.
    """
    raw = (raw_phone or '').strip()
    if not raw:
        return None
    compact = re.sub(r'[\s\-\(\)]+', '', raw)
    if compact.startswith('00'):
        compact = '+' + compact[2:]
    if not _E164_RE.match(compact):
        return None
    return compact


def validate_whatsapp_template_config(config) -> tuple[dict, Optional[str]]:
    """
    Validate Meta WhatsApp template metadata strictly against approved
    naming, language code, and LingoCast's whitelisted placeholders.
    """
    if not isinstance(config, dict) or not config:
        return {}, 'WhatsApp delivery requires an approved Meta template configuration.'

    template_name = str(config.get('template_name') or '').strip()
    language_code = str(config.get('language_code') or '').strip()
    body_parameters = config.get('body_parameters', [])

    if not template_name or not _TEMPLATE_NAME_RE.match(template_name):
        return {}, 'WhatsApp template_name must use lowercase letters, digits, or underscores.'

    if not language_code or not _META_LANG_RE.match(language_code):
        return {}, 'Valid Meta WhatsApp template language_code (e.g., en_US, hi, ur) is required.'

    if body_parameters is None:
        body_parameters = []
    if not isinstance(body_parameters, list):
        return {}, 'WhatsApp body_parameters must be an ordered list of whitelisted placeholder keys.'

    cleaned_params: list[str] = []
    for key in body_parameters:
        if not isinstance(key, str) or key not in ALLOWED_PLACEHOLDERS:
            return {}, f"Unsupported WhatsApp template parameter '{key}'. Only whitelisted placeholders are allowed."
        cleaned_params.append(key)

    return {
        'template_name': template_name,
        'language_code': language_code,
        'body_parameters': cleaned_params,
    }, None


def resolve_whatsapp_template_payload(record) -> tuple[Optional[dict], Optional[str]]:
    """
    Build a Meta Cloud API template payload for a DeliveryRecord.
    Prevents sending ordinary free-form campaign bodies as templates.
    """
    job_ctx = getattr(record.distribution_job, 'execution_context', None) or {}
    raw_config = job_ctx.get('whatsapp_template') if isinstance(job_ctx, dict) else None
    if not raw_config and record.campaign_content_id:
        raw_config = getattr(record.campaign_content, 'whatsapp_template_config', None)

    if not raw_config:
        return None, (
            'WhatsApp delivery requires an approved Meta template configuration; '
            'free-form campaign content cannot be sent as a template.'
        )

    cleaned, err = validate_whatsapp_template_config(raw_config)
    if err:
        return None, err

    payload: dict = {
        'name': cleaned['template_name'],
        'language': {'code': cleaned['language_code']},
    }

    if cleaned['body_parameters']:
        ctx = build_campaign_delivery_context(
            campaign=record.campaign,
            organization=record.organization,
            recipient=record.recipient,
            audience_record=record.audience_record,
            language_code=record.delivered_language or 'en',
        )
        params = []
        for key in cleaned['body_parameters']:
            val = str(ctx.get(key) or '').strip()
            if not val:
                return None, f"Missing required WhatsApp template parameter value for '{key}'."
            params.append({'type': 'text', 'text': val[:1024]})
        payload['components'] = [{'type': 'body', 'parameters': params}]

    return payload, None
