import logging
import smtplib
from unittest.mock import MagicMock, patch
import pytest
from django.test import override_settings

from apps.authentication.models import Recipient, StaffUser
from apps.campaigns.models import Campaign, CampaignContent, CampaignStatus, ContentApprovalStatus
from apps.channels.models import Channel, ChannelType, DeliveryMediumCode
from apps.distributions.adapters import GmailSMTPEmailAdapter, SimulatedEmailAdapter, get_channel_adapter
from apps.distributions.models import (
    AttemptStatus,
    DeliveryRecord,
    DeliveryStatus,
    DistributionJob,
    DistributionJobStatus,
)
from apps.distributions.tasks import deliver_single_record
from apps.organizations.models import Organization, OrganizationMembership


@pytest.fixture
def smtp_setup(db):
    org = Organization.objects.create(name='Public Health Dept', slug='public-health-smtp')
    admin = StaffUser.objects.create_user(email='admin-smtp@civic.org', password='Password123!', full_name='SMTP Admin')
    membership = OrganizationMembership.objects.create(
        organization=org,
        staff_user=admin,
        role='ORG_ADMIN',
    )
    campaign = Campaign.objects.create(
        organization=org,
        title='Multilingual Health Notice',
        description='Public awareness campaign',
        status=CampaignStatus.APPROVED,
        created_by_membership=membership,
    )
    content = CampaignContent.objects.create(
        campaign=campaign,
        language='hi',
        subject='स्वास्थ्य सूचना — LingoCast',
        content='कृपया स्वच्छ पानी पिएं اور صحت کا خیال رکھیں۔',
        approval_status=ContentApprovalStatus.APPROVED,
    )

    ch_email = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.EMAIL)
    ch_sms = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.SMS)
    ch_wa = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.WHATSAPP)
    ch_web = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.WEB_BROADCAST)

    personal_rcp = Recipient.objects.create(
        email='personal.inbox@gmail.com',
        full_name='Personal Inbox',
        phone='+919800000001',
        preferred_language='hi',
    )
    personal_rcp.set_password('Password123!')
    personal_rcp.save()

    other_rcp = Recipient.objects.create(
        email='unlisted.user@gmail.com',
        full_name='Unlisted User',
        phone='+919800000002',
        preferred_language='en',
    )
    other_rcp.set_password('Password123!')
    other_rcp.save()

    synth_rcp = Recipient.objects.create(
        email='citizen.099@example.org',
        full_name='Synthetic Citizen',
        phone='+919800000099',
        preferred_language='en',
    )
    synth_rcp.set_password('Password123!')
    synth_rcp.save()

    return {
        'org': org,
        'membership': membership,
        'campaign': campaign,
        'content': content,
        'ch_email': ch_email,
        'ch_sms': ch_sms,
        'ch_wa': ch_wa,
        'ch_web': ch_web,
        'personal_rcp': personal_rcp,
        'other_rcp': other_rcp,
        'synth_rcp': synth_rcp,
    }


def _make_email_record(setup, recipient, channel=None, job=None, subject=None, body=None):
    ch = channel or setup['ch_email']
    if job is None:
        job = DistributionJob.objects.create(
            organization=setup['org'],
            campaign=setup['campaign'],
            created_by_membership=setup['membership'],
            status=DistributionJobStatus.PROCESSING,
        )
        job.channels.add(ch)
    return DeliveryRecord.objects.create(
        organization=setup['org'],
        campaign=setup['campaign'],
        distribution_job=job,
        channel=ch,
        campaign_content=setup['content'],
        recipient=recipient,
        delivered_language='hi',
        rendered_subject=subject if subject is not None else setup['content'].subject,
        rendered_body=body if body is not None else setup['content'].content,
        status=DeliveryStatus.QUEUED,
    )


def _mock_smtp_context():
    mock_server = MagicMock()
    mock_cm = MagicMock()
    mock_cm.__enter__.return_value = mock_server
    mock_cm.__exit__.return_value = False
    return mock_cm, mock_server


@pytest.mark.django_db
@override_settings(
    SMTP_HOST='smtp.gmail.com',
    SMTP_PORT='587',
    SMTP_USER='sender@gmail.com',
    SMTP_PASSWORD='super-secret-app-password',
    EMAIL_FROM_ADDRESS='sender@gmail.com',
    EMAIL_USE_TLS=True,
)
def test_default_simulated_email_remains_active_even_when_smtp_configured(smtp_setup):
    assert isinstance(get_channel_adapter(DeliveryMediumCode.EMAIL), SimulatedEmailAdapter)
    rec = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])

    with patch('apps.distributions.adapters.smtplib.SMTP') as mock_smtp:
        deliver_single_record(str(rec.id))
        mock_smtp.assert_not_called()

    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.DELIVERED
    assert rec.provider_reference.startswith('sim-email-')


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'EMAIL': 'REAL_SANDBOX', 'SMS': 'SIMULATED', 'WHATSAPP': 'SIMULATED', 'WEB_BROADCAST': 'SIMULATED'},
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.inbox@gmail.com'],
    SMTP_HOST='smtp.gmail.com',
    SMTP_PORT='587',
    SMTP_USER='sender@gmail.com',
    SMTP_PASSWORD='super-secret-app-password',
    EMAIL_FROM_ADDRESS='sender@gmail.com',
    EMAIL_FROM_NAME='LingoCast Civic Alerts',
    EMAIL_USE_TLS=True,
)
def test_gmail_smtp_submission_unicode_and_sent_status(smtp_setup):
    assert isinstance(get_channel_adapter(DeliveryMediumCode.EMAIL, 'REAL_SANDBOX'), GmailSMTPEmailAdapter)
    rec = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])
    mock_cm, mock_server = _mock_smtp_context()

    with patch('apps.distributions.adapters.smtplib.SMTP', return_value=mock_cm) as mock_smtp:
        deliver_single_record(str(rec.id))
        mock_smtp.assert_called_once_with(host='smtp.gmail.com', port=587, timeout=15)

    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with('sender@gmail.com', 'super-secret-app-password')
    mock_server.send_message.assert_called_once()

    sent_msg = mock_server.send_message.call_args[0][0]
    assert 'LingoCast Civic Alerts <sender@gmail.com>' == sent_msg['From']
    assert sent_msg['To'] == 'personal.inbox@gmail.com'
    assert 'स्वास्थ्य सूचना' in sent_msg['Subject']
    assert 'स्वच्छ पानी' in sent_msg.get_content()
    assert 'صحت کا خیال' in sent_msg.get_content()

    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.SENT
    assert rec.delivered_at is None
    assert rec.provider_reference.startswith('<')
    assert rec.attempts.first().status == AttemptStatus.SENT


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'EMAIL': 'REAL_SANDBOX'},
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.inbox@gmail.com'],
    SMTP_HOST='smtp.gmail.com',
    SMTP_PORT='587',
    SMTP_USER='',
    SMTP_PASSWORD='',
    EMAIL_FROM_ADDRESS='',
    EMAIL_USE_TLS=True,
)
def test_missing_smtp_config_fails_closed(smtp_setup):
    rec = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])
    with patch('apps.distributions.adapters.smtplib.SMTP') as mock_smtp:
        deliver_single_record(str(rec.id))
        mock_smtp.assert_not_called()

    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.FAILED
    assert rec.error_code == 'INVALID_SMTP_CONFIG'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'EMAIL': 'REAL_SANDBOX'},
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.inbox@gmail.com'],
    SMTP_HOST='smtp.gmail.com',
    SMTP_PORT='587',
    SMTP_USER='sender@gmail.com',
    SMTP_PASSWORD='super-secret-app-password',
    EMAIL_FROM_ADDRESS='sender@gmail.com',
    EMAIL_USE_TLS=True,
)
def test_smtp_auth_failure_is_permanent_and_does_not_leak_secrets(smtp_setup, caplog):
    rec = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])
    mock_cm, mock_server = _mock_smtp_context()
    mock_server.login.side_effect = smtplib.SMTPAuthenticationError(535, b'5.7.8 Bad credentials super-secret-app-password')

    with caplog.at_level(logging.WARNING):
        with patch('apps.distributions.adapters.smtplib.SMTP', return_value=mock_cm):
            deliver_single_record(str(rec.id))

    rec.refresh_from_db()
    attempt = rec.attempts.first()
    assert rec.status == DeliveryStatus.FAILED
    assert rec.error_code == 'SMTP_AUTH_FAILED'
    assert rec.attempt_count == 1
    assert attempt.retry_eligible is False
    assert 'super-secret-app-password' not in rec.error_message
    assert 'super-secret-app-password' not in attempt.error_message
    assert 'super-secret-app-password' not in caplog.text


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'EMAIL': 'REAL_SANDBOX'},
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.inbox@gmail.com'],
    SMTP_HOST='smtp.gmail.com',
    SMTP_PORT='587',
    SMTP_USER='sender@gmail.com',
    SMTP_PASSWORD='super-secret-app-password',
    EMAIL_FROM_ADDRESS='sender@gmail.com',
    EMAIL_USE_TLS=True,
)
def test_smtp_transient_and_permanent_classification_and_retry_reevaluation(smtp_setup):
    # 1. Transient connection failure retries max 3 total attempts
    rec_trans = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])
    with patch('apps.distributions.adapters.smtplib.SMTP', side_effect=smtplib.SMTPConnectError(421, 'Try later')):
        deliver_single_record.apply(args=[str(rec_trans.id)])

    rec_trans.refresh_from_db()
    assert rec_trans.attempt_count == 3
    assert rec_trans.attempts.count() == 3
    assert rec_trans.status == DeliveryStatus.FAILED
    assert rec_trans.error_code == 'SMTP_TRANSIENT_ERROR'

    # 2. Permanent 550 recipient refusal does not retry
    rec_perm = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])
    mock_cm, mock_server = _mock_smtp_context()
    mock_server.send_message.side_effect = smtplib.SMTPRecipientsRefused({'personal.inbox@gmail.com': (550, b'User unknown')})
    with patch('apps.distributions.adapters.smtplib.SMTP', return_value=mock_cm):
        deliver_single_record(str(rec_perm.id))

    rec_perm.refresh_from_db()
    assert rec_perm.attempt_count == 1
    assert rec_perm.status == DeliveryStatus.BOUNCED
    assert rec_perm.error_code == 'SMTP_PERMANENT_REJECTED'

    # 3. Retry must re-evaluate safety controls (kill switch toggled off before retry)
    rec_reeval = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])
    with override_settings(REAL_DELIVERY_ENABLED=False):
        with patch('apps.distributions.adapters.smtplib.SMTP') as mock_smtp:
            deliver_single_record(str(rec_reeval.id))
            mock_smtp.assert_not_called()
    rec_reeval.refresh_from_db()
    assert rec_reeval.status == DeliveryStatus.FAILED
    assert rec_reeval.error_code == 'KILL_SWITCH_ACTIVE'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'EMAIL': 'REAL_SANDBOX', 'SMS': 'SIMULATED', 'WHATSAPP': 'SIMULATED', 'WEB_BROADCAST': 'SIMULATED'},
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.inbox@gmail.com', 'citizen.099@example.org'],
    REAL_DELIVERY_MAX_PER_JOB='1',
    SMTP_HOST='smtp.gmail.com',
    SMTP_PORT='587',
    SMTP_USER='sender@gmail.com',
    SMTP_PASSWORD='super-secret-app-password',
    EMAIL_FROM_ADDRESS='sender@gmail.com',
    EMAIL_USE_TLS=True,
)
def test_email_allowlist_synthetic_cap_and_other_channels_unaffected(smtp_setup):
    rec_ok = _make_email_record(smtp_setup, smtp_setup['personal_rcp'])
    rec_unlisted = _make_email_record(smtp_setup, smtp_setup['other_rcp'], job=rec_ok.distribution_job)
    rec_synth = _make_email_record(smtp_setup, smtp_setup['synth_rcp'], job=rec_ok.distribution_job)
    rec_sms = _make_email_record(smtp_setup, smtp_setup['personal_rcp'], channel=smtp_setup['ch_sms'], job=rec_ok.distribution_job)
    rec_wa = _make_email_record(smtp_setup, smtp_setup['personal_rcp'], channel=smtp_setup['ch_wa'], job=rec_ok.distribution_job)
    rec_web = _make_email_record(smtp_setup, smtp_setup['personal_rcp'], channel=smtp_setup['ch_web'], job=rec_ok.distribution_job)

    mock_cm, _ = _mock_smtp_context()
    with patch('apps.distributions.adapters.smtplib.SMTP', return_value=mock_cm) as mock_smtp:
        deliver_single_record(str(rec_ok.id))
        deliver_single_record(str(rec_unlisted.id))
        deliver_single_record(str(rec_synth.id))
        deliver_single_record(str(rec_sms.id))
        deliver_single_record(str(rec_wa.id))
        deliver_single_record(str(rec_web.id))
        assert mock_smtp.call_count == 1

    rec_ok.refresh_from_db()
    rec_unlisted.refresh_from_db()
    rec_synth.refresh_from_db()
    rec_sms.refresh_from_db()
    rec_wa.refresh_from_db()
    rec_web.refresh_from_db()

    assert rec_ok.status == DeliveryStatus.SENT
    assert rec_unlisted.status == DeliveryStatus.FAILED
    assert rec_unlisted.error_code == 'ALLOWLIST_BLOCKED'
    assert rec_synth.status == DeliveryStatus.FAILED
    assert rec_synth.error_code == 'SYNTHETIC_DESTINATION_BLOCKED'
    assert rec_sms.status == DeliveryStatus.DELIVERED
    assert rec_sms.provider_reference.startswith('sim-sms-')
    assert rec_wa.status == DeliveryStatus.DELIVERED
    assert rec_wa.provider_reference.startswith('sim-whatsapp-')
    assert rec_web.status == DeliveryStatus.DELIVERED
    assert rec_web.provider_reference.startswith('sim-web_broadcast-')
