from abc import ABC, abstractmethod
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
import json
import logging
import smtplib
import ssl
from typing import Iterable, Optional
import uuid
import requests
from django.conf import settings
from django.utils import timezone
from pywebpush import WebPushException, webpush
from apps.channels.models import DeliveryMediumCode
from apps.distributions.whatsapp import normalize_e164_phone

logger = logging.getLogger("lingocast.apps.distributions.adapters")


@dataclass
class AdapterDeliveryResult:
    success: bool
    terminal_status: str  # 'DELIVERED', 'SENT', 'FAILED', 'BOUNCED'
    provider_reference: str
    error_classification: str = 'NONE'  # 'NONE', 'TRANSIENT', 'PERMANENT'
    error_code: str = ''
    error_message: str = ''
    retry_eligible: bool = False


class ChannelAdapterInterface(ABC):
    """Base contract for all simulated (and future real) multi-channel delivery adapters."""
    medium_code: str
    max_body_chars: Optional[int] = None

    @abstractmethod
    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        """Return an error string if invalid/permanent failure, or None if valid."""
        pass

    def deliver(
        self,
        *,
        subject: str,
        body: str,
        target_address: str,
        simulation_mode: str = 'NORMAL',
        attempt_number: int = 1,
    ) -> AdapterDeliveryResult:
        validation_err = self.validate_content(subject, body, target_address)
        if validation_err:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='VALIDATION_ERROR',
                error_message=validation_err,
                retry_eligible=False,
            )

        if simulation_mode == 'SIMULATE_PERMANENT':
            return AdapterDeliveryResult(
                success=False,
                terminal_status='BOUNCED' if self.medium_code == DeliveryMediumCode.EMAIL else 'FAILED',
                provider_reference=f"sim-{self.medium_code.lower()}-err-{uuid.uuid4().hex[:10]}",
                error_classification='PERMANENT',
                error_code='SIMULATED_PERMANENT_FAILURE',
                error_message=f"Simulated permanent delivery failure on {self.medium_code} for {target_address}.",
                retry_eligible=False,
            )

        if simulation_mode == 'SIMULATE_TRANSIENT':
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference=f"sim-{self.medium_code.lower()}-tmp-{uuid.uuid4().hex[:10]}",
                error_classification='TRANSIENT',
                error_code='SIMULATED_TRANSIENT_TIMEOUT',
                error_message=f"Simulated transient gateway timeout on {self.medium_code} (attempt {attempt_number}).",
                retry_eligible=True,
            )

        # Normal simulation: succeed cleanly with realistic simulated provider reference
        return AdapterDeliveryResult(
            success=True,
            terminal_status='DELIVERED',
            provider_reference=f"sim-{self.medium_code.lower()}-{uuid.uuid4().hex[:12]}",
            error_classification='NONE',
            retry_eligible=False,
        )


class SimulatedEmailAdapter(ChannelAdapterInterface):
    medium_code = DeliveryMediumCode.EMAIL
    max_body_chars = 5000

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        if not target_address or '@' not in target_address:
            return 'Valid recipient email address is required for EMAIL delivery.'
        if not body or not body.strip():
            return 'Email body cannot be empty.'
        if len(body) > self.max_body_chars:
            return f'Email body exceeds {self.max_body_chars} characters.'
        return None


class SimulatedSMSAdapter(ChannelAdapterInterface):
    medium_code = DeliveryMediumCode.SMS
    max_body_chars = 160

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        if not target_address or not target_address.strip():
            return 'Phone number is required for SMS delivery.'
        if not body or not body.strip():
            return 'SMS body cannot be empty.'
        return None


class SimulatedWhatsAppAdapter(ChannelAdapterInterface):
    medium_code = DeliveryMediumCode.WHATSAPP
    max_body_chars = 1024

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        if not target_address or not target_address.strip():
            return 'Phone number is required for WhatsApp delivery.'
        if not body or not body.strip():
            return 'WhatsApp message cannot be empty.'
        if len(body) > self.max_body_chars:
            return f'WhatsApp message exceeds {self.max_body_chars} characters.'
        return None


class SimulatedPushAdapter(ChannelAdapterInterface):
    medium_code = DeliveryMediumCode.PUSH
    max_body_chars = 100

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        if not target_address or not target_address.strip():
            return 'Recipient or device target is required for PUSH delivery.'
        if not body or not body.strip():
            return 'Push notification body cannot be empty.'
        return None


class SimulatedWebBroadcastAdapter(ChannelAdapterInterface):
    medium_code = DeliveryMediumCode.WEB_BROADCAST
    max_body_chars = 5000

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        if not target_address or not target_address.strip():
            return 'Recipient portal target is required for WEB_BROADCAST delivery.'
        if not body or not body.strip():
            return 'Web Broadcast body cannot be empty.'
        return None


class NativeWebPushAdapter(ChannelAdapterInterface):
    """
    Native Web Push (VAPID) adapter using pywebpush.
    Provider acceptance returns terminal_status='SENT' (not 'DELIVERED'),
    because push service acceptance does not confirm device presentation.
    """
    medium_code = DeliveryMediumCode.PUSH
    max_body_chars = 100

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        if not body or not body.strip():
            return 'Push notification body cannot be empty.'
        return None

    def deliver_to_subscriptions(
        self,
        *,
        subject: str,
        body: str,
        subscriptions: Iterable,
        url: str = '/portal/communications',
    ) -> AdapterDeliveryResult:
        validation_err = self.validate_content(subject, body, 'push-subscriptions')
        if validation_err:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='VALIDATION_ERROR',
                error_message=validation_err,
                retry_eligible=False,
            )

        subs = list(subscriptions)
        if not subs:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='NO_ACTIVE_PUSH_SUBSCRIPTION',
                error_message='Recipient has no active browser push subscriptions.',
                retry_eligible=False,
            )

        vapid_private_key = getattr(settings, 'VAPID_PRIVATE_KEY', '').strip()
        claim_email = getattr(settings, 'VAPID_CLAIM_EMAIL', '').strip()
        if not vapid_private_key or not claim_email:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='INVALID_VAPID_CONFIG',
                error_message='VAPID credentials are not configured.',
                retry_eligible=False,
            )

        sub_claim = claim_email if claim_email.lower().startswith('mailto:') else f"mailto:{claim_email}"
        payload = json.dumps({
            'title': (subject or 'LingoCast Alert').strip()[:120],
            'body': body.strip()[:500],
            'url': url,
        })

        accepted_refs: list[str] = []
        transient_errors: list[str] = []
        permanent_errors: list[str] = []
        expired_count = 0
        now = timezone.now()

        for sub in subs:
            try:
                response = webpush(
                    subscription_info={
                        'endpoint': sub.endpoint,
                        'keys': {
                            'p256dh': sub.p256dh,
                            'auth': sub.auth,
                        },
                    },
                    data=payload,
                    vapid_private_key=vapid_private_key,
                    vapid_claims={'sub': sub_claim},
                    timeout=10,
                )
                status_code = getattr(response, 'status_code', 201)
                accepted_refs.append(f"webpush-{status_code}-{uuid.uuid4().hex[:10]}")
                sub.last_used_at = now
                sub.save(update_fields=['last_used_at', 'updated_at'])
            except WebPushException as exc:
                resp = getattr(exc, 'response', None)
                status_code = getattr(resp, 'status_code', None)
                if status_code in (404, 410):
                    expired_count += 1
                    sub.is_active = False
                    sub.deactivated_at = now
                    sub.deactivation_reason = f"PUSH_SERVICE_{status_code}"
                    sub.save(update_fields=['is_active', 'deactivated_at', 'deactivation_reason', 'updated_at'])
                    permanent_errors.append(f"Push subscription expired (HTTP {status_code}).")
                elif status_code in (429, 500, 502, 503, 504) or status_code is None:
                    transient_errors.append(f"Transient push service error (HTTP {status_code or 'network'}).")
                else:
                    permanent_errors.append(f"Push service rejected request (HTTP {status_code}).")
            except Exception:
                transient_errors.append('Transient network error contacting push service.')

        if accepted_refs:
            return AdapterDeliveryResult(
                success=True,
                terminal_status='SENT',
                provider_reference=accepted_refs[0],
                error_classification='NONE',
                retry_eligible=False,
            )

        if transient_errors:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='TRANSIENT',
                error_code='PUSH_TRANSIENT_ERROR',
                error_message=transient_errors[0],
                retry_eligible=True,
            )

        err_code = 'PUSH_SUBSCRIPTION_EXPIRED' if expired_count > 0 else 'PUSH_PERMANENT_ERROR'
        return AdapterDeliveryResult(
            success=False,
            terminal_status='FAILED',
            provider_reference='',
            error_classification='PERMANENT',
            error_code=err_code,
            error_message=permanent_errors[0] if permanent_errors else 'Push delivery failed.',
            retry_eligible=False,
        )


class GmailSMTPEmailAdapter(ChannelAdapterInterface):
    """
    Gmail SMTP (STARTTLS) email adapter.
    Successful SMTP submission returns terminal_status='SENT' (not 'DELIVERED'),
    because SMTP server acceptance does not confirm inbox delivery or open.
    """
    medium_code = DeliveryMediumCode.EMAIL
    max_body_chars = 5000

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        addr = (target_address or '').strip()
        if not addr or '@' not in addr or any(ch.isspace() for ch in addr):
            return 'Valid recipient email address is required for EMAIL delivery.'
        domain = addr.split('@')[-1]
        if '.' not in domain:
            return 'Valid recipient email domain is required for EMAIL delivery.'
        if not body or not body.strip():
            return 'Email body cannot be empty.'
        if len(body) > self.max_body_chars:
            return f'Email body exceeds {self.max_body_chars} characters.'
        return None

    def deliver(
        self,
        *,
        subject: str,
        body: str,
        target_address: str,
        simulation_mode: str = 'NORMAL',
        attempt_number: int = 1,
    ) -> AdapterDeliveryResult:
        validation_err = self.validate_content(subject, body, target_address)
        if validation_err:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='VALIDATION_ERROR',
                error_message=validation_err,
                retry_eligible=False,
            )

        host = str(getattr(settings, 'SMTP_HOST', '') or '').strip()
        port_raw = str(getattr(settings, 'SMTP_PORT', '587') or '').strip()
        smtp_user = str(getattr(settings, 'SMTP_USER', '') or '').strip()
        smtp_password = str(getattr(settings, 'SMTP_PASSWORD', '') or '').strip()
        from_address = str(getattr(settings, 'EMAIL_FROM_ADDRESS', '') or '').strip()
        from_name = str(getattr(settings, 'EMAIL_FROM_NAME', 'LingoCast') or 'LingoCast').strip()
        use_tls = getattr(settings, 'EMAIL_USE_TLS', False) is True

        try:
            port = int(port_raw)
        except (TypeError, ValueError):
            port = 0

        try:
            timeout = int(str(getattr(settings, 'SMTP_TIMEOUT_SECONDS', '15') or '15').strip())
        except (TypeError, ValueError):
            timeout = 15

        if not (use_tls and host and 1 <= port <= 65535 and smtp_user and smtp_password and from_address):
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='INVALID_SMTP_CONFIG',
                error_message='SMTP configuration is incomplete or invalid.',
                retry_eligible=False,
            )

        clean_subject = (subject or 'LingoCast Notification').replace('\r', ' ').replace('\n', ' ').strip()
        clean_from_name = from_name.replace('\r', ' ').replace('\n', ' ').strip()
        from_domain = from_address.split('@')[-1]
        message_id = make_msgid(domain=from_domain)

        msg = EmailMessage()
        msg['Subject'] = clean_subject
        msg['From'] = formataddr((clean_from_name, from_address)) if clean_from_name else from_address
        msg['To'] = target_address.strip()
        msg['Message-ID'] = message_id
        msg.set_content(body, subtype='plain', charset='utf-8')

        try:
            with smtplib.SMTP(host=host, port=port, timeout=max(1, timeout)) as server:
                server.ehlo()
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
                server.login(smtp_user, smtp_password)
                server.send_message(msg)

            return AdapterDeliveryResult(
                success=True,
                terminal_status='SENT',
                provider_reference=message_id[:255],
                error_classification='NONE',
                retry_eligible=False,
            )
        except smtplib.SMTPAuthenticationError:
            logger.warning("Gmail SMTP authentication failed during attempt=%s.", attempt_number)
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='SMTP_AUTH_FAILED',
                error_message='SMTP authentication failed. Verify local SMTP credentials.',
                retry_eligible=False,
            )
        except (smtplib.SMTPRecipientsRefused, smtplib.SMTPSenderRefused) as exc:
            smtp_code = getattr(exc, 'smtp_code', None)
            if smtp_code is None and isinstance(getattr(exc, 'recipients', None), dict) and exc.recipients:
                first_err = next(iter(exc.recipients.values()))
                if isinstance(first_err, tuple) and first_err:
                    smtp_code = first_err[0]
            if isinstance(smtp_code, int) and 400 <= smtp_code < 500:
                return AdapterDeliveryResult(
                    success=False,
                    terminal_status='FAILED',
                    provider_reference='',
                    error_classification='TRANSIENT',
                    error_code='SMTP_TRANSIENT_REJECTED',
                    error_message=f'Temporary SMTP rejection (code {smtp_code}); eligible for retry.',
                    retry_eligible=True,
                )
            return AdapterDeliveryResult(
                success=False,
                terminal_status='BOUNCED' if smtp_code in (550, 551, 553) else 'FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='SMTP_PERMANENT_REJECTED',
                error_message='Recipient or sender permanently rejected by SMTP server.',
                retry_eligible=False,
            )
        except smtplib.SMTPResponseException as exc:
            smtp_code = getattr(exc, 'smtp_code', 500)
            if 400 <= smtp_code < 500:
                return AdapterDeliveryResult(
                    success=False,
                    terminal_status='FAILED',
                    provider_reference='',
                    error_classification='TRANSIENT',
                    error_code='SMTP_TRANSIENT_ERROR',
                    error_message=f'Temporary SMTP server error (code {smtp_code}); eligible for retry.',
                    retry_eligible=True,
                )
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='SMTP_PERMANENT_ERROR',
                error_message=f'Permanent SMTP server error (code {smtp_code}).',
                retry_eligible=False,
            )
        except (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected, TimeoutError, OSError, smtplib.SMTPException):
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='TRANSIENT',
                error_code='SMTP_CONNECTION_ERROR',
                error_message='Transient network or SMTP connection failure.',
                retry_eligible=True,
            )


class WhatsAppCloudAPIAdapter(ChannelAdapterInterface):
    """
    Official Meta WhatsApp Business Cloud API adapter (template-based messaging).
    Successful HTTP submission returns terminal_status='SENT' (not 'DELIVERED')
    with Meta's wamid; confirmed delivery/read updates arrive via signed webhooks.
    """
    medium_code = DeliveryMediumCode.WHATSAPP
    max_body_chars = 1024

    _AUTH_ERROR_CODES = {10, 190, 200}
    _TEMPLATE_ERROR_CODES = {132000, 132001, 132005, 132007, 132012, 132015, 132016}
    _RECIPIENT_ERROR_CODES = {100, 131026, 131030, 131047, 131051}
    _RATE_LIMIT_ERROR_CODES = {4, 17, 80007, 130429, 131048, 131056}

    def validate_content(self, subject: str, body: str, target_address: str) -> Optional[str]:
        if not normalize_e164_phone(target_address):
            return 'Valid E.164 phone number is required for WhatsApp delivery.'
        return None

    def deliver_template(
        self,
        *,
        target_phone: str,
        template_payload: dict,
        attempt_number: int = 1,
    ) -> AdapterDeliveryResult:
        normalized_phone = normalize_e164_phone(target_phone)
        if not normalized_phone:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='VALIDATION_ERROR',
                error_message='Valid E.164 phone number is required for WhatsApp delivery.',
                retry_eligible=False,
            )

        if not isinstance(template_payload, dict) or not template_payload.get('name'):
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='WHATSAPP_TEMPLATE_REQUIRED',
                error_message='Approved Meta WhatsApp template payload is required.',
                retry_eligible=False,
            )

        access_token = str(getattr(settings, 'WHATSAPP_ACCESS_TOKEN', '') or '').strip()
        phone_number_id = str(getattr(settings, 'WHATSAPP_PHONE_NUMBER_ID', '') or '').strip()
        api_version = str(getattr(settings, 'WHATSAPP_API_VERSION', 'v25.0') or 'v25.0').strip()
        try:
            timeout = int(str(getattr(settings, 'WHATSAPP_TIMEOUT_SECONDS', '15') or '15').strip())
        except (TypeError, ValueError):
            timeout = 15

        if not (access_token and phone_number_id and api_version):
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='INVALID_WHATSAPP_CONFIG',
                error_message='WhatsApp Cloud API credentials are incomplete.',
                retry_eligible=False,
            )

        url = f"https://graph.facebook.com/{api_version}/{phone_number_id}/messages"
        headers = {
            'Authorization': f"Bearer {access_token}",
            'Content-Type': 'application/json',
        }
        body_json = {
            'messaging_product': 'whatsapp',
            'to': normalized_phone.lstrip('+'),
            'type': 'template',
            'template': template_payload,
        }

        try:
            resp = requests.post(url, headers=headers, json=body_json, timeout=max(1, timeout))
        except requests.ConnectTimeout:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='TRANSIENT',
                error_code='WHATSAPP_CONNECT_TIMEOUT',
                error_message='Connection timeout before reaching WhatsApp Cloud API.',
                retry_eligible=True,
            )
        except requests.ReadTimeout:
            # Request was already transmitted; avoid blind retries to prevent duplicate WhatsApp sends.
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='WHATSAPP_READ_TIMEOUT_UNKNOWN_STATE',
                error_message='Read timeout awaiting WhatsApp Cloud API response; retry suppressed to avoid duplicate send.',
                retry_eligible=False,
            )
        except requests.ConnectionError:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='TRANSIENT',
                error_code='WHATSAPP_CONNECTION_ERROR',
                error_message='Transient network error contacting WhatsApp Cloud API.',
                retry_eligible=True,
            )
        except requests.RequestException:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='WHATSAPP_REQUEST_ERROR',
                error_message='WhatsApp Cloud API request failed.',
                retry_eligible=False,
            )

        try:
            data = resp.json() if resp.content else {}
        except ValueError:
            data = {}

        if 200 <= resp.status_code < 300:
            messages = data.get('messages') if isinstance(data, dict) else None
            wamid = ''
            if isinstance(messages, list) and messages and isinstance(messages[0], dict):
                wamid = str(messages[0].get('id') or '').strip()
            return AdapterDeliveryResult(
                success=True,
                terminal_status='SENT',
                provider_reference=(wamid or f"wa-{uuid.uuid4().hex[:12]}")[:255],
                error_classification='NONE',
                retry_eligible=False,
            )

        err_obj = data.get('error') if isinstance(data, dict) and isinstance(data.get('error'), dict) else {}
        meta_code = err_obj.get('code')
        if resp.status_code in (401, 403) or meta_code in self._AUTH_ERROR_CODES:
            logger.warning("WhatsApp Cloud API auth/permission failure status=%s code=%s attempt=%s", resp.status_code, meta_code, attempt_number)
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='WHATSAPP_AUTH_FAILED',
                error_message='WhatsApp Cloud API authentication or permission error.',
                retry_eligible=False,
            )

        if meta_code in self._TEMPLATE_ERROR_CODES:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='WHATSAPP_TEMPLATE_ERROR',
                error_message=f'WhatsApp template rejected or unavailable (code {meta_code}).',
                retry_eligible=False,
            )

        if meta_code in self._RECIPIENT_ERROR_CODES:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='PERMANENT',
                error_code='WHATSAPP_RECIPIENT_ERROR',
                error_message=f'WhatsApp recipient rejected or not allowlisted (code {meta_code}).',
                retry_eligible=False,
            )

        if resp.status_code == 429 or resp.status_code >= 500 or meta_code in self._RATE_LIMIT_ERROR_CODES:
            return AdapterDeliveryResult(
                success=False,
                terminal_status='FAILED',
                provider_reference='',
                error_classification='TRANSIENT',
                error_code='WHATSAPP_TRANSIENT_ERROR',
                error_message=f'Temporary WhatsApp Cloud API error (HTTP {resp.status_code}); eligible for retry.',
                retry_eligible=True,
            )

        return AdapterDeliveryResult(
            success=False,
            terminal_status='FAILED',
            provider_reference='',
            error_classification='PERMANENT',
            error_code='WHATSAPP_PERMANENT_ERROR',
            error_message=f'WhatsApp Cloud API rejected message (HTTP {resp.status_code}).',
            retry_eligible=False,
        )


ADAPTER_REGISTRY: dict[str, ChannelAdapterInterface] = {
    DeliveryMediumCode.EMAIL: SimulatedEmailAdapter(),
    DeliveryMediumCode.SMS: SimulatedSMSAdapter(),
    DeliveryMediumCode.WHATSAPP: SimulatedWhatsAppAdapter(),
    DeliveryMediumCode.PUSH: SimulatedPushAdapter(),
    DeliveryMediumCode.WEB_BROADCAST: SimulatedWebBroadcastAdapter(),
}


def get_channel_adapter(medium_code: Optional[str], delivery_mode: str = 'SIMULATED') -> ChannelAdapterInterface:
    code = (medium_code or DeliveryMediumCode.WEB_BROADCAST).upper()
    if code == DeliveryMediumCode.EMAIL and delivery_mode in ('REAL_SANDBOX', 'REAL_LIVE'):
        return GmailSMTPEmailAdapter()
    if code == DeliveryMediumCode.WHATSAPP and delivery_mode in ('REAL_SANDBOX', 'REAL_LIVE'):
        return WhatsAppCloudAPIAdapter()
    if code == DeliveryMediumCode.PUSH and delivery_mode in ('REAL_SANDBOX', 'REAL_LIVE'):
        return NativeWebPushAdapter()
    return ADAPTER_REGISTRY.get(code, ADAPTER_REGISTRY[DeliveryMediumCode.WEB_BROADCAST])
