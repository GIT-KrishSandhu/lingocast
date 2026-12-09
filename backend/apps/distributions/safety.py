from dataclasses import dataclass
import logging
import re
from typing import Optional
from django.conf import settings
from django.db.models import Q
from apps.channels.models import DeliveryMediumCode
from apps.distributions.models import AttemptStatus, DeliveryRecord, DeliveryStatus
from apps.distributions.whatsapp import normalize_e164_phone

logger = logging.getLogger("lingocast.apps.distributions.safety")


class DeliveryMode:
    SIMULATED = 'SIMULATED'
    REAL_SANDBOX = 'REAL_SANDBOX'
    REAL_LIVE = 'REAL_LIVE'


VALID_DELIVERY_MODES = {
    DeliveryMode.SIMULATED,
    DeliveryMode.REAL_SANDBOX,
    DeliveryMode.REAL_LIVE,
}

SYNTHETIC_EMAIL_DOMAINS = (
    '@example.org',
    '@example.com',
    '@example.net',
    '@example.edu',
)

# Channels with an implemented real-delivery adapter in Stage 3.5 Phase 1, 1B & 2.
REAL_PROVIDER_ENABLED_CHANNELS = {
    DeliveryMediumCode.EMAIL,
    DeliveryMediumCode.WHATSAPP,
    DeliveryMediumCode.PUSH,
}


@dataclass(frozen=True)
class SafetyCheckResult:
    allowed: bool
    mode: str
    error_code: str = ''
    error_message: str = ''


def mask_destination(value: Optional[str]) -> str:
    """Mask email, phone, or URL destinations before logging."""
    raw = (value or '').strip()
    if not raw:
        return '<empty>'
    if '@' in raw:
        local, _, domain = raw.partition('@')
        prefix = local[:1] if local else '*'
        return f"{prefix}***@{domain}"
    if raw.startswith('http://') or raw.startswith('https://'):
        return f"{raw[:24]}..."
    if len(raw) <= 4:
        return '****'
    return f"***{raw[-4:]}"


def is_synthetic_email(email: Optional[str]) -> bool:
    normalized = (email or '').strip().lower()
    if not normalized:
        return False
    return any(normalized.endswith(domain) for domain in SYNTHETIC_EMAIL_DOMAINS)


def is_synthetic_record(record: DeliveryRecord) -> bool:
    """
    Detect seeded/synthetic recipient or audience destinations so they can
    never be routed to an external provider even if allowlists are misconfigured.
    """
    emails = [
        getattr(record.recipient, 'email', '') if record.recipient_id else '',
        getattr(record.audience_record, 'email', '') if record.audience_record_id else '',
    ]
    return any(is_synthetic_email(email) for email in emails)


def get_channel_delivery_mode(medium_code: str) -> str:
    modes = getattr(settings, 'DELIVERY_CHANNEL_MODES', None)
    if not isinstance(modes, dict):
        return 'INVALID'
    mode = modes.get(medium_code, DeliveryMode.SIMULATED)
    if not isinstance(mode, str):
        return 'INVALID'
    normalized = mode.strip().upper()
    if normalized not in VALID_DELIVERY_MODES:
        return 'INVALID'
    return normalized


def _parse_positive_int(raw_value) -> Optional[int]:
    try:
        parsed = int(str(raw_value).strip())
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _is_valid_vapid_config() -> bool:
    pub = getattr(settings, 'VAPID_PUBLIC_KEY', '')
    priv = getattr(settings, 'VAPID_PRIVATE_KEY', '')
    claim = getattr(settings, 'VAPID_CLAIM_EMAIL', '')
    if not isinstance(pub, str) or not isinstance(priv, str) or not isinstance(claim, str):
        return False
    pub, priv, claim = pub.strip(), priv.strip(), claim.strip()
    if not pub or not priv or not claim:
        return False
    email_part = claim[7:] if claim.lower().startswith('mailto:') else claim
    return '@' in email_part and '.' in email_part.split('@')[-1]


def _is_valid_smtp_config() -> bool:
    host = getattr(settings, 'SMTP_HOST', '')
    port_raw = getattr(settings, 'SMTP_PORT', '')
    user = getattr(settings, 'SMTP_USER', '')
    password = getattr(settings, 'SMTP_PASSWORD', '')
    from_addr = getattr(settings, 'EMAIL_FROM_ADDRESS', '')
    use_tls = getattr(settings, 'EMAIL_USE_TLS', False)

    if use_tls is not True:
        return False
    if not all(isinstance(v, str) and v.strip() for v in (host, user, password, from_addr)):
        return False
    if any(ch.isspace() for ch in host.strip()) or any(ch.isspace() for ch in from_addr.strip()):
        return False
    port = _parse_positive_int(port_raw)
    if port is None or port > 65535:
        return False
    from_email = from_addr.strip()
    if '@' not in from_email or '.' not in from_email.split('@')[-1] or is_synthetic_email(from_email):
        return False
    return True


_WA_API_VERSION_RE = re.compile(r'^v\d+\.\d+$')


def _is_valid_whatsapp_config() -> bool:
    token = getattr(settings, 'WHATSAPP_ACCESS_TOKEN', '')
    phone_id = getattr(settings, 'WHATSAPP_PHONE_NUMBER_ID', '')
    version = getattr(settings, 'WHATSAPP_API_VERSION', '')
    if not all(isinstance(v, str) and v.strip() for v in (token, phone_id, version)):
        return False
    if not phone_id.strip().isdigit():
        return False
    if not _WA_API_VERSION_RE.match(version.strip()):
        return False
    return True


def _is_allowlisted(record: DeliveryRecord, medium_code: str, target_address: str) -> tuple[bool, str]:
    allow_emails = {
        str(e).strip().lower()
        for e in getattr(settings, 'REAL_DELIVERY_ALLOWLIST_EMAILS', [])
        if str(e).strip()
    }
    allow_phones = {
        str(p).strip()
        for p in getattr(settings, 'REAL_DELIVERY_ALLOWLIST_PHONES', [])
        if str(p).strip()
    }
    allow_recipient_ids = {
        str(r).strip().lower()
        for r in getattr(settings, 'REAL_DELIVERY_ALLOWLIST_RECIPIENT_IDS', [])
        if str(r).strip()
    }

    if not (allow_emails or allow_phones or allow_recipient_ids):
        return False, 'ALLOWLIST_EMPTY'

    if medium_code == DeliveryMediumCode.EMAIL:
        return (target_address.strip().lower() in allow_emails), 'ALLOWLIST_BLOCKED'

    if medium_code == DeliveryMediumCode.SMS:
        return (target_address.strip() in allow_phones), 'ALLOWLIST_BLOCKED'

    if medium_code == DeliveryMediumCode.WHATSAPP:
        normalized_target = normalize_e164_phone(target_address)
        if not normalized_target:
            return False, 'ALLOWLIST_BLOCKED'
        normalized_allow_phones = {
            norm for p in allow_phones if (norm := normalize_e164_phone(p)) is not None
        }
        return (normalized_target in normalized_allow_phones), 'ALLOWLIST_BLOCKED'

    if medium_code == DeliveryMediumCode.PUSH:
        if not record.recipient_id or not record.recipient:
            return False, 'ALLOWLIST_BLOCKED'
        rec_email = (record.recipient.email or '').strip().lower()
        rec_id = str(record.recipient.id).strip().lower()
        if rec_email in allow_emails or rec_id in allow_recipient_ids:
            return True, ''
        return False, 'ALLOWLIST_BLOCKED'

    return False, 'ALLOWLIST_BLOCKED'


def evaluate_real_delivery_safety(record: DeliveryRecord, target_address: str) -> SafetyCheckResult:
    """
    Central fail-closed safety gate evaluated before every delivery attempt
    (initial and retries). Ensures real delivery cannot occur unless explicitly
    enabled, configured, allowlisted (in REAL_SANDBOX), non-synthetic, and
    within the per-job send cap.
    """
    medium = record.channel.medium_code or DeliveryMediumCode.WEB_BROADCAST
    mode = get_channel_delivery_mode(medium)

    if mode == 'INVALID':
        logger.warning(
            "Blocked delivery for record=%s channel=%s: invalid delivery mode configuration.",
            record.id,
            medium,
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='INVALID_CHANNEL_MODE',
            error_message=f"Invalid delivery mode configured for {medium}. Failing closed.",
        )

    if mode == DeliveryMode.SIMULATED:
        return SafetyCheckResult(allowed=True, mode=DeliveryMode.SIMULATED)

    # Web Broadcast is strictly in-app persistence; never routes externally.
    if medium == DeliveryMediumCode.WEB_BROADCAST:
        return SafetyCheckResult(allowed=True, mode=DeliveryMode.SIMULATED)

    # Global kill switch check
    if getattr(settings, 'REAL_DELIVERY_ENABLED', False) is not True:
        logger.warning(
            "Blocked real delivery for record=%s channel=%s: global REAL_DELIVERY_ENABLED kill switch is off.",
            record.id,
            medium,
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='KILL_SWITCH_ACTIVE',
            error_message='Real delivery is globally disabled (REAL_DELIVERY_ENABLED=False).',
        )

    # Channel provider availability check (fail closed for unimplemented providers)
    if medium not in REAL_PROVIDER_ENABLED_CHANNELS:
        logger.warning(
            "Blocked real delivery for record=%s channel=%s: no real provider implemented in Phase 1.",
            record.id,
            medium,
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='PROVIDER_NOT_CONFIGURED',
            error_message=f"No real delivery provider is enabled for {medium} in this phase.",
        )

    # Channel-specific configuration check
    if medium == DeliveryMediumCode.PUSH and not _is_valid_vapid_config():
        logger.warning(
            "Blocked real PUSH delivery for record=%s: VAPID configuration is missing or invalid.",
            record.id,
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='INVALID_VAPID_CONFIG',
            error_message='VAPID configuration is incomplete or invalid. Failing closed.',
        )

    if medium == DeliveryMediumCode.EMAIL and not _is_valid_smtp_config():
        logger.warning(
            "Blocked real EMAIL delivery for record=%s: SMTP configuration is missing or invalid.",
            record.id,
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='INVALID_SMTP_CONFIG',
            error_message='SMTP configuration is incomplete or invalid. Failing closed.',
        )

    if medium == DeliveryMediumCode.WHATSAPP and not _is_valid_whatsapp_config():
        logger.warning(
            "Blocked real WHATSAPP delivery for record=%s: WhatsApp Cloud API configuration is missing or invalid.",
            record.id,
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='INVALID_WHATSAPP_CONFIG',
            error_message='WhatsApp Cloud API configuration is incomplete or invalid. Failing closed.',
        )

    # Synthetic destination protection (applies to both REAL_SANDBOX and REAL_LIVE)
    if is_synthetic_record(record) or is_synthetic_email(target_address):
        logger.warning(
            "Blocked real delivery for synthetic destination record=%s channel=%s target=%s.",
            record.id,
            medium,
            mask_destination(target_address),
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='SYNTHETIC_DESTINATION_BLOCKED',
            error_message='Synthetic recipient destinations are permanently blocked from real delivery.',
        )

    # Sandbox allowlist enforcement
    if mode == DeliveryMode.REAL_SANDBOX:
        ok, err_code = _is_allowlisted(record, medium, target_address)
        if not ok:
            logger.warning(
                "Blocked REAL_SANDBOX delivery for record=%s channel=%s target=%s code=%s.",
                record.id,
                medium,
                mask_destination(target_address),
                err_code,
            )
            msg = (
                'REAL_SANDBOX allowlist is empty. Failing closed.'
                if err_code == 'ALLOWLIST_EMPTY'
                else 'Destination is not on the verified REAL_SANDBOX allowlist.'
            )
            return SafetyCheckResult(
                allowed=False,
                mode=mode,
                error_code=err_code,
                error_message=msg,
            )

    # Per-job real delivery cap enforcement (checked on every attempt including retries)
    max_per_job = _parse_positive_int(getattr(settings, 'REAL_DELIVERY_MAX_PER_JOB', 5))
    if max_per_job is None:
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='INVALID_JOB_SEND_CAP',
            error_message='REAL_DELIVERY_MAX_PER_JOB is invalid. Failing closed.',
        )

    sent_or_active_count = (
        DeliveryRecord.objects.filter(distribution_job_id=record.distribution_job_id)
        .exclude(id=record.id)
        .filter(
            Q(status__in=[DeliveryStatus.SENT, DeliveryStatus.DELIVERED, DeliveryStatus.READ])
            | Q(attempts__status__in=[AttemptStatus.SENT, AttemptStatus.DELIVERED, AttemptStatus.PROCESSING])
        )
        .distinct()
        .count()
    )
    if sent_or_active_count >= max_per_job:
        logger.warning(
            "Blocked real delivery for record=%s job=%s: per-job cap (%s) reached.",
            record.id,
            record.distribution_job_id,
            max_per_job,
        )
        return SafetyCheckResult(
            allowed=False,
            mode=mode,
            error_code='JOB_SEND_CAP_EXCEEDED',
            error_message=f"Per-job real delivery cap ({max_per_job}) exceeded.",
        )

    return SafetyCheckResult(allowed=True, mode=mode)
