from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import uuid
from apps.channels.models import DeliveryMediumCode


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


ADAPTER_REGISTRY: dict[str, ChannelAdapterInterface] = {
    DeliveryMediumCode.EMAIL: SimulatedEmailAdapter(),
    DeliveryMediumCode.SMS: SimulatedSMSAdapter(),
    DeliveryMediumCode.WHATSAPP: SimulatedWhatsAppAdapter(),
    DeliveryMediumCode.PUSH: SimulatedPushAdapter(),
    DeliveryMediumCode.WEB_BROADCAST: SimulatedWebBroadcastAdapter(),
}


def get_channel_adapter(medium_code: Optional[str]) -> ChannelAdapterInterface:
    code = (medium_code or DeliveryMediumCode.WEB_BROADCAST).upper()
    return ADAPTER_REGISTRY.get(code, ADAPTER_REGISTRY[DeliveryMediumCode.WEB_BROADCAST])
