import hashlib
import hmac
import json
import logging
from types import SimpleNamespace
from unittest.mock import patch
import pytest
import requests
from django.test import override_settings
from rest_framework.test import APIClient

from apps.authentication.models import Recipient, StaffUser
from apps.campaigns.models import Campaign, CampaignContent, CampaignStatus, ContentApprovalStatus
from apps.channels.models import Channel, ChannelType, DeliveryMediumCode
from apps.distributions.adapters import SimulatedWhatsAppAdapter, WhatsAppCloudAPIAdapter, get_channel_adapter
from apps.distributions.models import (
    AttemptStatus,
    DeliveryRecord,
    DeliveryStatus,
    DistributionJob,
    DistributionJobStatus,
)
from apps.distributions.serializers import CreateDistributionJobSerializer
from apps.distributions.tasks import _resolve_target_address, deliver_single_record
from apps.organizations.models import Organization, OrganizationMembership


@pytest.fixture
def wa_setup(db):
    org = Organization.objects.create(name='Disaster Relief Dept', slug='disaster-relief-wa')
    admin = StaffUser.objects.create_user(email='admin-wa@civic.org', password='Password123!', full_name='WA Admin')
    membership = OrganizationMembership.objects.create(
        organization=org,
        staff_user=admin,
        role='ORG_ADMIN',
    )
    campaign = Campaign.objects.create(
        organization=org,
        title='Flood Safety Advisory',
        description='Public awareness campaign',
        status=CampaignStatus.APPROVED,
        created_by_membership=membership,
    )
    content = CampaignContent.objects.create(
        campaign=campaign,
        language='hi',
        subject='बाढ़ सुरक्षा सूचना',
        content='सुरक्षित स्थान पर जाएं।',
        approval_status=ContentApprovalStatus.APPROVED,
        whatsapp_template_config={
            'template_name': 'civic_flood_alert',
            'language_code': 'hi',
            'body_parameters': ['recipient_name', 'city'],
        },
    )
    content_no_tpl = CampaignContent.objects.create(
        campaign=campaign,
        language='en',
        subject='Free-form Notice',
        content='This is ordinary free-form text.',
        approval_status=ContentApprovalStatus.APPROVED,
        whatsapp_template_config={},
    )

    ch_wa = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.WHATSAPP)
    ch_sms = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.SMS)
    ch_web = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.WEB_BROADCAST)

    personal_rcp = Recipient.objects.create(
        email='personal.wa@gmail.com',
        full_name='आशा शर्मा',
        phone='+919876500001',
        preferred_language='hi',
    )
    personal_rcp.set_password('Password123!')
    personal_rcp.save()

    other_rcp = Recipient.objects.create(
        email='other.wa@gmail.com',
        full_name='Other User',
        phone='+919876500002',
        preferred_language='en',
    )
    other_rcp.set_password('Password123!')
    other_rcp.save()

    no_phone_rcp = Recipient.objects.create(
        email='nophone.wa@gmail.com',
        full_name='No Phone User',
        phone='',
        preferred_language='en',
    )
    no_phone_rcp.set_password('Password123!')
    no_phone_rcp.save()

    synth_rcp = Recipient.objects.create(
        email='citizen.050@example.org',
        full_name='Synthetic User',
        phone='+919876500050',
        preferred_language='en',
    )
    synth_rcp.set_password('Password123!')
    synth_rcp.save()

    return {
        'org': org,
        'membership': membership,
        'campaign': campaign,
        'content': content,
        'content_no_tpl': content_no_tpl,
        'ch_wa': ch_wa,
        'ch_sms': ch_sms,
        'ch_web': ch_web,
        'personal_rcp': personal_rcp,
        'other_rcp': other_rcp,
        'no_phone_rcp': no_phone_rcp,
        'synth_rcp': synth_rcp,
    }


def _make_wa_record(setup, recipient, channel=None, content=None, job=None):
    ch = channel or setup['ch_wa']
    cnt = content or setup['content']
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
        campaign_content=cnt,
        recipient=recipient,
        delivered_language=cnt.language,
        rendered_subject=cnt.subject,
        rendered_body=cnt.content,
        status=DeliveryStatus.QUEUED,
    )


def _mock_resp(status_code=200, json_data=None):
    raw = json.dumps(json_data or {}).encode('utf-8')
    return SimpleNamespace(
        status_code=status_code,
        content=raw,
        json=lambda: (json_data or {}),
    )


def _sign_webhook(body_bytes: bytes, secret: str) -> str:
    return 'sha256=' + hmac.new(secret.encode('utf-8'), body_bytes, hashlib.sha256).hexdigest()


@pytest.mark.django_db
@override_settings(
    WHATSAPP_ACCESS_TOKEN='secret-wa-token',
    WHATSAPP_PHONE_NUMBER_ID='123456789012345',
    WHATSAPP_API_VERSION='v21.0',
)
def test_default_simulated_whatsapp_preserved_even_with_credentials(wa_setup):
    assert isinstance(get_channel_adapter(DeliveryMediumCode.WHATSAPP), SimulatedWhatsAppAdapter)
    rec = _make_wa_record(wa_setup, wa_setup['personal_rcp'])

    with patch('apps.distributions.adapters.requests.post') as mock_post:
        deliver_single_record(str(rec.id))
        mock_post.assert_not_called()

    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.DELIVERED
    assert rec.provider_reference.startswith('sim-whatsapp-')


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'WHATSAPP': 'REAL_SANDBOX', 'SMS': 'SIMULATED', 'WEB_BROADCAST': 'SIMULATED'},
    REAL_DELIVERY_ALLOWLIST_PHONES=['+919876500001'],
    WHATSAPP_ACCESS_TOKEN='secret-wa-token',
    WHATSAPP_PHONE_NUMBER_ID='123456789012345',
    WHATSAPP_API_VERSION='v21.0',
)
def test_whatsapp_cloud_api_template_submission_and_sent_status(wa_setup):
    assert isinstance(get_channel_adapter(DeliveryMediumCode.WHATSAPP, 'REAL_SANDBOX'), WhatsAppCloudAPIAdapter)
    rec = _make_wa_record(wa_setup, wa_setup['personal_rcp'])

    wamid = 'wamid.HBgMOTE5ODc2NTAwMDAxFQIAERgSQTBCMTIzNDU2Nzg5MA=='
    with patch('apps.distributions.adapters.requests.post', return_value=_mock_resp(200, {'messages': [{'id': wamid}]})) as mock_post:
        deliver_single_record(str(rec.id))
        mock_post.assert_called_once()

    call_kwargs = mock_post.call_args.kwargs
    assert mock_post.call_args.args[0] == 'https://graph.facebook.com/v21.0/123456789012345/messages'
    assert call_kwargs['headers']['Authorization'] == 'Bearer secret-wa-token'
    sent_payload = call_kwargs['json']
    assert sent_payload['messaging_product'] == 'whatsapp'
    assert sent_payload['to'] == '919876500001'
    assert sent_payload['type'] == 'template'
    assert sent_payload['template']['name'] == 'civic_flood_alert'
    assert sent_payload['template']['language'] == {'code': 'hi'}
    assert sent_payload['template']['components'][0]['parameters'] == [
        {'type': 'text', 'text': 'आशा शर्मा'},
        {'type': 'text', 'text': 'Mumbai'},
    ]

    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.SENT
    assert rec.delivered_at is None
    assert rec.provider_reference == wamid
    assert rec.attempts.first().status == AttemptStatus.SENT


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'WHATSAPP': 'REAL_SANDBOX'},
    REAL_DELIVERY_ALLOWLIST_PHONES=['+919876500001'],
    WHATSAPP_ACCESS_TOKEN='',
    WHATSAPP_PHONE_NUMBER_ID='',
    WHATSAPP_API_VERSION='v21.0',
)
def test_missing_whatsapp_config_fails_closed(wa_setup):
    rec = _make_wa_record(wa_setup, wa_setup['personal_rcp'])
    with patch('apps.distributions.adapters.requests.post') as mock_post:
        deliver_single_record(str(rec.id))
        mock_post.assert_not_called()

    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.FAILED
    assert rec.error_code == 'INVALID_WHATSAPP_CONFIG'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'WHATSAPP': 'REAL_SANDBOX'},
    REAL_DELIVERY_ALLOWLIST_PHONES=['+919876500001'],
    WHATSAPP_ACCESS_TOKEN='secret-wa-token',
    WHATSAPP_PHONE_NUMBER_ID='123456789012345',
    WHATSAPP_API_VERSION='v21.0',
)
def test_whatsapp_blocks_freeform_without_template_and_rejects_bad_placeholders(wa_setup):
    # Free-form content without whatsapp_template_config is blocked
    rec_no_tpl = _make_wa_record(wa_setup, wa_setup['personal_rcp'], content=wa_setup['content_no_tpl'])
    with patch('apps.distributions.adapters.requests.post') as mock_post:
        deliver_single_record(str(rec_no_tpl.id))
        mock_post.assert_not_called()

    rec_no_tpl.refresh_from_db()
    assert rec_no_tpl.status == DeliveryStatus.FAILED
    assert rec_no_tpl.error_code == 'WHATSAPP_TEMPLATE_REQUIRED'

    # Arbitrary non-whitelisted placeholder rejected by serializer
    ser = CreateDistributionJobSerializer(data={
        'channel_ids': [str(wa_setup['ch_wa'].id)],
        'whatsapp_template': {
            'template_name': 'hello_world',
            'language_code': 'en_US',
            'body_parameters': ['arbitrary_unsafe_token'],
        },
    })
    assert ser.is_valid() is False
    assert 'whatsapp_template' in ser.errors


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'WHATSAPP': 'REAL_SANDBOX'},
    REAL_DELIVERY_ALLOWLIST_PHONES=['+919876500001'],
    WHATSAPP_ACCESS_TOKEN='secret-wa-token',
    WHATSAPP_PHONE_NUMBER_ID='123456789012345',
    WHATSAPP_API_VERSION='v21.0',
)
def test_whatsapp_failure_classifications_retries_and_no_secret_leakage(wa_setup, caplog):
    # 1. Auth error (401 / code 190) -> permanent, no retry, no token leakage
    rec_auth = _make_wa_record(wa_setup, wa_setup['personal_rcp'])
    with caplog.at_level(logging.WARNING):
        with patch('apps.distributions.adapters.requests.post', return_value=_mock_resp(401, {'error': {'code': 190, 'message': 'Invalid OAuth secret-wa-token'}})):
            deliver_single_record(str(rec_auth.id))
    rec_auth.refresh_from_db()
    assert rec_auth.status == DeliveryStatus.FAILED
    assert rec_auth.error_code == 'WHATSAPP_AUTH_FAILED'
    assert rec_auth.attempt_count == 1
    assert 'secret-wa-token' not in rec_auth.error_message
    assert 'secret-wa-token' not in caplog.text

    # 2. Template error (code 132001) -> permanent
    rec_tpl = _make_wa_record(wa_setup, wa_setup['personal_rcp'])
    with patch('apps.distributions.adapters.requests.post', return_value=_mock_resp(404, {'error': {'code': 132001}})):
        deliver_single_record(str(rec_tpl.id))
    rec_tpl.refresh_from_db()
    assert rec_tpl.status == DeliveryStatus.FAILED
    assert rec_tpl.error_code == 'WHATSAPP_TEMPLATE_ERROR'

    # 3. ReadTimeout -> permanent (avoid duplicate WhatsApp send when acceptance unknown)
    rec_rt = _make_wa_record(wa_setup, wa_setup['personal_rcp'])
    with patch('apps.distributions.adapters.requests.post', side_effect=requests.ReadTimeout('read timed out')):
        deliver_single_record.apply(args=[str(rec_rt.id)])
    rec_rt.refresh_from_db()
    assert rec_rt.attempt_count == 1
    assert rec_rt.error_code == 'WHATSAPP_READ_TIMEOUT_UNKNOWN_STATE'

    # 4. Rate limit 429 -> transient, max 3 total attempts
    rec_429 = _make_wa_record(wa_setup, wa_setup['personal_rcp'])
    with patch('apps.distributions.adapters.requests.post', return_value=_mock_resp(429, {'error': {'code': 130429}})):
        deliver_single_record.apply(args=[str(rec_429.id)])
    rec_429.refresh_from_db()
    assert rec_429.attempt_count == 3
    assert rec_429.attempts.count() == 3
    assert rec_429.status == DeliveryStatus.FAILED
    assert rec_429.error_code == 'WHATSAPP_TRANSIENT_ERROR'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'WHATSAPP': 'REAL_SANDBOX', 'SMS': 'SIMULATED', 'WEB_BROADCAST': 'SIMULATED'},
    REAL_DELIVERY_ALLOWLIST_PHONES=['+919876500001', '+919876500050'],
    REAL_DELIVERY_MAX_PER_JOB='1',
    WHATSAPP_ACCESS_TOKEN='secret-wa-token',
    WHATSAPP_PHONE_NUMBER_ID='123456789012345',
    WHATSAPP_API_VERSION='v21.0',
)
def test_whatsapp_allowlist_synthetic_missing_phone_cap_and_other_channels(wa_setup):
    assert _resolve_target_address(wa_setup['ch_wa'], None, wa_setup['no_phone_rcp'], mode='REAL_SANDBOX') == ''

    rec_ok = _make_wa_record(wa_setup, wa_setup['personal_rcp'])
    rec_other = _make_wa_record(wa_setup, wa_setup['other_rcp'], job=rec_ok.distribution_job)
    rec_synth = _make_wa_record(wa_setup, wa_setup['synth_rcp'], job=rec_ok.distribution_job)
    rec_sms = _make_wa_record(wa_setup, wa_setup['personal_rcp'], channel=wa_setup['ch_sms'], job=rec_ok.distribution_job)
    rec_web = _make_wa_record(wa_setup, wa_setup['personal_rcp'], channel=wa_setup['ch_web'], job=rec_ok.distribution_job)

    with patch('apps.distributions.adapters.requests.post', return_value=_mock_resp(200, {'messages': [{'id': 'wamid.cap1'}]})) as mock_post:
        deliver_single_record(str(rec_ok.id))
        deliver_single_record(str(rec_other.id))
        deliver_single_record(str(rec_synth.id))
        deliver_single_record(str(rec_sms.id))
        deliver_single_record(str(rec_web.id))
        assert mock_post.call_count == 1

    rec_ok.refresh_from_db()
    rec_other.refresh_from_db()
    rec_synth.refresh_from_db()
    rec_sms.refresh_from_db()
    rec_web.refresh_from_db()

    assert rec_ok.status == DeliveryStatus.SENT
    assert rec_other.status == DeliveryStatus.FAILED
    assert rec_other.error_code == 'ALLOWLIST_BLOCKED'
    assert rec_synth.status == DeliveryStatus.FAILED
    assert rec_synth.error_code == 'SYNTHETIC_DESTINATION_BLOCKED'
    assert rec_sms.status == DeliveryStatus.DELIVERED
    assert rec_web.status == DeliveryStatus.DELIVERED


@pytest.mark.django_db
@override_settings(
    WHATSAPP_APP_SECRET='meta-app-secret-123',
    WHATSAPP_WEBHOOK_VERIFY_TOKEN='verify-token-xyz',
)
def test_whatsapp_webhook_verification_signature_idempotency_and_ordering(wa_setup):
    client = APIClient()
    url = '/api/v1/distributions/webhooks/whatsapp/'

    # 1. GET challenge verification
    bad_get = client.get(url, {'hub.mode': 'subscribe', 'hub.verify_token': 'wrong', 'hub.challenge': '12345'})
    assert bad_get.status_code == 403

    ok_get = client.get(url, {'hub.mode': 'subscribe', 'hub.verify_token': 'verify-token-xyz', 'hub.challenge': '98765'})
    assert ok_get.status_code == 200
    assert ok_get.content == b'98765'

    # 2. Seed SENT WhatsApp DeliveryRecord with wamid
    rec = _make_wa_record(wa_setup, wa_setup['personal_rcp'])
    rec.status = DeliveryStatus.SENT
    rec.provider_reference = 'wamid.test123'
    rec.save(update_fields=['status', 'provider_reference', 'updated_at'])

    def post_status(wa_status, ts='1710000100', sig_override=None):
        payload = {
            'object': 'whatsapp_business_account',
            'entry': [{
                'changes': [{
                    'value': {
                        'statuses': [{
                            'id': 'wamid.test123',
                            'status': wa_status,
                            'timestamp': ts,
                            'recipient_id': '919876500001',
                        }]
                    }
                }]
            }],
        }
        raw = json.dumps(payload).encode('utf-8')
        sig = sig_override if sig_override is not None else _sign_webhook(raw, 'meta-app-secret-123')
        return client.post(url, data=raw, content_type='application/json', HTTP_X_HUB_SIGNATURE_256=sig)

    # Invalid signature rejected
    assert post_status('delivered', sig_override='sha256=deadbeef').status_code == 403
    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.SENT

    # Valid delivered -> read progression
    assert post_status('delivered', ts='1710000100').status_code == 200
    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.DELIVERED
    assert rec.delivered_at is not None

    # Duplicate delivered is idempotent
    assert post_status('delivered', ts='1710000105').status_code == 200
    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.DELIVERED

    # Valid read
    assert post_status('read', ts='1710000200').status_code == 200
    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.READ
    assert rec.read_at is not None

    # Out-of-order sent / failed after READ must NOT regress status
    assert post_status('sent', ts='1710000050').status_code == 200
    assert post_status('failed', ts='1710000060').status_code == 200
    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.READ


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'WHATSAPP': 'REAL_SANDBOX'},
    REAL_DELIVERY_ALLOWLIST_PHONES=['+919876500001'],
    WHATSAPP_ACCESS_TOKEN='secret-wa-token',
    WHATSAPP_PHONE_NUMBER_ID='123456789012345',
)
def test_whatsapp_hello_world_en_us_and_default_api_version(wa_setup):
    ser = CreateDistributionJobSerializer(data={
        'channel_ids': [str(wa_setup['ch_wa'].id)],
        'whatsapp_template': {
            'template_name': 'hello_world',
            'language_code': 'en_US',
        },
    })
    assert ser.is_valid(), ser.errors

    job = DistributionJob.objects.create(
        organization=wa_setup['org'],
        campaign=wa_setup['campaign'],
        created_by_membership=wa_setup['membership'],
        status=DistributionJobStatus.PROCESSING,
        execution_context={'whatsapp_template': ser.validated_data['whatsapp_template']},
    )
    job.channels.add(wa_setup['ch_wa'])
    rec = _make_wa_record(wa_setup, wa_setup['personal_rcp'], content=wa_setup['content_no_tpl'], job=job)

    wamid = 'wamid.hello_world_test'
    with patch('apps.distributions.adapters.requests.post', return_value=_mock_resp(200, {'messages': [{'id': wamid}]})) as mock_post:
        deliver_single_record(str(rec.id))
        mock_post.assert_called_once()

    assert mock_post.call_args.args[0] == 'https://graph.facebook.com/v25.0/123456789012345/messages'
    sent_payload = mock_post.call_args.kwargs['json']
    assert sent_payload == {
        'messaging_product': 'whatsapp',
        'to': '919876500001',
        'type': 'template',
        'template': {
            'name': 'hello_world',
            'language': {'code': 'en_US'},
        },
    }
    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.SENT
    assert rec.provider_reference == wamid
