from django.utils import timezone
from apps.core.languages import get_language_display_name, normalize_language_code
from apps.templates.placeholders import safe_render_template


def build_campaign_delivery_context(
    campaign,
    organization,
    recipient=None,
    audience_record=None,
    language_code: str = 'en',
) -> dict:
    """
    Build the template placeholder context for a specific recipient/audience target
    within a campaign delivery or portal inbox view.
    """
    recipient_name = (
        (getattr(recipient, 'full_name', None) or '').strip()
        or (getattr(audience_record, 'full_name', None) or '').strip()
        or 'Citizen'
    )
    city = (getattr(audience_record, 'city', None) or '').strip() or 'Mumbai'
    state = (getattr(audience_record, 'state', None) or '').strip() or 'Maharashtra'
    lang_code = normalize_language_code(language_code) or 'en'

    ref_dt = getattr(campaign, 'starts_at', None) or timezone.now()
    date_str = ref_dt.strftime('%d %B %Y')

    return {
        'recipient_name': recipient_name,
        'organization_name': organization.name if organization else 'LingoCast',
        'campaign_title': campaign.title if campaign else '',
        'preferred_language': get_language_display_name(lang_code),
        'state': state,
        'city': city,
        'date': date_str,
        'contact_info': 'support@lingocast.gov.in / 1800-111-222',
    }


def render_campaign_message(
    subject: str,
    body: str,
    context: dict,
    fallback_subject: str = '',
) -> tuple[str, str]:
    """
    Render campaign subject and body using the whitelisted placeholder engine.
    """
    raw_subject = subject or fallback_subject
    rendered_subject = safe_render_template(raw_subject, context)
    rendered_body = safe_render_template(body or '', context)
    return rendered_subject, rendered_body

