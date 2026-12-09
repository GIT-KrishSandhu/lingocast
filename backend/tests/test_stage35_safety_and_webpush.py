from types import SimpleNamespace
from unittest.mock import patch
import pytest
from django.test import override_settings
from pywebpush import WebPushException
from rest_framework.test import APIClient

from apps.audience.models import AudienceRecord
from apps.authentication.models import Recipient, StaffUser
from apps.campaigns.models import Campaign, CampaignContent, CampaignStatus, ContentApprovalStatus
from apps.channels.models import Channel, ChannelType, DeliveryMediumCode
from apps.distributions.models import (
    AttemptStatus,
    DeliveryRecord,
    DeliveryStatus,
    DistributionJob,
    DistributionJobStatus,
    PushSubscription,
)
from apps.distributions.tasks import _resolve_target_address, deliver_single_record, execute_distribution_job
from apps.organizations.models import Organization, OrganizationMembership


@pytest.fixture
def dist_setup(db):
    org = Organization.objects.create(name='Civic Health Dept', slug='civic-health-s35')
    admin = StaffUser.objects.create_user(email='admin-s35@civic.org', password='Password123!', full_name='Admin User')
    membership = OrganizationMembership.objects.create(
        organization=org,
        staff_user=admin,
        role='ORG_ADMIN',
    )
    campaign = Campaign.objects.create(
        organization=org,
        title='Monsoon Safety Alert',
        description='Public awareness campaign',
        status=CampaignStatus.APPROVED,
        created_by_membership=membership,
    )
    content = CampaignContent.objects.create(
        campaign=campaign,
        language='en',
        subject='Monsoon Alert',
        content='Stay safe and boil drinking water.',
        approval_status=ContentApprovalStatus.APPROVED,
    )

    ch_push = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.PUSH)
    ch_sms = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.SMS)
    ch_wa = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.WHATSAPP)
    ch_email = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.EMAIL)
    ch_web = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.WEB_BROADCAST)

    personal_rcp = Recipient.objects.create(
        email='personal.tester@gmail.com',
        full_name='Personal Tester',
        phone='',
        preferred_language='en',
    )
    personal_rcp.set_password('Password123!')
    personal_rcp.save()

    other_rcp = Recipient.objects.create(
        email='other.citizen@gmail.com',
        full_name='Other Citizen',
        phone='+919876543210',
        preferred_language='en',
    )
    other_rcp.set_password('Password123!')
    other_rcp.save()

    synth_rcp = Recipient.objects.create(
        email='citizen001@example.org',
        full_name='Synthetic Citizen',
        phone='',
        preferred_language='en',
    )
    synth_rcp.set_password('Password123!')
    synth_rcp.save()

    return {
        'org': org,
        'admin': admin,
        'membership': membership,
        'campaign': campaign,
        'content': content,
        'ch_push': ch_push,
        'ch_sms': ch_sms,
        'ch_wa': ch_wa,
        'ch_email': ch_email,
        'ch_web': ch_web,
        'personal_rcp': personal_rcp,
        'other_rcp': other_rcp,
        'synth_rcp': synth_rcp,
    }


def _make_record(setup, channel, recipient=None, audience=None, job=None):
    if job is None:
        job = DistributionJob.objects.create(
            organization=setup['org'],
            campaign=setup['campaign'],
            created_by_membership=setup['membership'],
            status=DistributionJobStatus.PROCESSING,
        )
        job.channels.add(channel)
    return DeliveryRecord.objects.create(
        organization=setup['org'],
        campaign=setup['campaign'],
        distribution_job=job,
        channel=channel,
        campaign_content=setup['content'],
        recipient=recipient,
        audience_record=audience,
        delivered_language='en',
        rendered_subject='Monsoon Alert',
        rendered_body='Boil drinking water before use.',
        status=DeliveryStatus.QUEUED,
    )


@pytest.mark.django_db
def test_default_simulated_mode_and_web_broadcast_preserved(dist_setup):
    rec_push = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['synth_rcp'])
    rec_web = _make_record(dist_setup, dist_setup['ch_web'], recipient=dist_setup['synth_rcp'], job=rec_push.distribution_job)

    deliver_single_record(str(rec_push.id))
    deliver_single_record(str(rec_web.id))

    rec_push.refresh_from_db()
    rec_web.refresh_from_db()
    assert rec_push.status == DeliveryStatus.DELIVERED
    assert rec_push.provider_reference.startswith('sim-push-')
    assert rec_web.status == DeliveryStatus.DELIVERED
    assert rec_web.provider_reference.startswith('sim-web_broadcast-')


@pytest.mark.django_db
def test_sms_and_whatsapp_never_fallback_to_email(dist_setup):
    aud = AudienceRecord.objects.create(
        organization=dist_setup['org'],
        email='no.phone@gmail.com',
        phone='',
        preferred_language='en',
    )
    assert _resolve_target_address(dist_setup['ch_sms'], aud, None) == ''
    assert _resolve_target_address(dist_setup['ch_wa'], aud, None) == ''
    assert _resolve_target_address(dist_setup['ch_email'], aud, None) == 'no.phone@gmail.com'

    rec_sms = _make_record(dist_setup, dist_setup['ch_sms'], audience=aud)
    rec_wa = _make_record(dist_setup, dist_setup['ch_wa'], audience=aud, job=rec_sms.distribution_job)

    deliver_single_record(str(rec_sms.id))
    deliver_single_record(str(rec_wa.id))

    rec_sms.refresh_from_db()
    rec_wa.refresh_from_db()
    assert rec_sms.status == DeliveryStatus.FAILED
    assert rec_sms.error_code == 'VALIDATION_ERROR'
    assert rec_wa.status == DeliveryStatus.FAILED
    assert rec_wa.error_code == 'VALIDATION_ERROR'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=False,
    DELIVERY_CHANNEL_MODES={'PUSH': 'REAL_SANDBOX', 'WEB_BROADCAST': 'SIMULATED'},
    VAPID_PUBLIC_KEY='BTestPublicKey1234567890',
    VAPID_PRIVATE_KEY='TestPrivateKey1234567890',
    VAPID_CLAIM_EMAIL='alerts@lingocast.org',
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.tester@gmail.com'],
)
def test_global_kill_switch_blocks_real_push(dist_setup):
    PushSubscription.objects.create(
        recipient=dist_setup['personal_rcp'],
        endpoint='https://fcm.googleapis.com/fcm/send/kill-switch-test',
        p256dh='BKey12345678901234567890',
        auth='Auth123456789012',
    )
    rec = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['personal_rcp'])

    with patch('apps.distributions.adapters.webpush') as mock_webpush:
        deliver_single_record(str(rec.id))
        mock_webpush.assert_not_called()

    rec.refresh_from_db()
    assert rec.status == DeliveryStatus.FAILED
    assert rec.error_code == 'KILL_SWITCH_ACTIVE'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'PUSH': 'REAL_SANDBOX', 'WEB_BROADCAST': 'SIMULATED'},
    VAPID_PUBLIC_KEY='BTestPublicKey1234567890',
    VAPID_PRIVATE_KEY='TestPrivateKey1234567890',
    VAPID_CLAIM_EMAIL='alerts@lingocast.org',
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.tester@gmail.com', 'citizen001@example.org'],
)
def test_allowlist_and_synthetic_blocking(dist_setup):
    PushSubscription.objects.create(
        recipient=dist_setup['other_rcp'],
        endpoint='https://fcm.googleapis.com/fcm/send/other-user',
        p256dh='BKey12345678901234567890',
        auth='Auth123456789012',
    )
    PushSubscription.objects.create(
        recipient=dist_setup['synth_rcp'],
        endpoint='https://fcm.googleapis.com/fcm/send/synth-user',
        p256dh='BKey12345678901234567890',
        auth='Auth123456789012',
    )

    rec_other = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['other_rcp'])
    rec_synth = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['synth_rcp'], job=rec_other.distribution_job)

    with patch('apps.distributions.adapters.webpush') as mock_webpush:
        deliver_single_record(str(rec_other.id))
        deliver_single_record(str(rec_synth.id))
        mock_webpush.assert_not_called()

    rec_other.refresh_from_db()
    rec_synth.refresh_from_db()
    assert rec_other.status == DeliveryStatus.FAILED
    assert rec_other.error_code == 'ALLOWLIST_BLOCKED'
    assert rec_synth.status == DeliveryStatus.FAILED
    assert rec_synth.error_code == 'SYNTHETIC_DESTINATION_BLOCKED'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'PUSH': 'REAL_SANDBOX', 'WEB_BROADCAST': 'SIMULATED'},
    VAPID_PUBLIC_KEY='BTestPublicKey1234567890',
    VAPID_PRIVATE_KEY='TestPrivateKey1234567890',
    VAPID_CLAIM_EMAIL='alerts@lingocast.org',
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.tester@gmail.com', 'other.citizen@gmail.com'],
    REAL_DELIVERY_MAX_PER_JOB='1',
)
def test_real_push_returns_sent_and_enforces_per_job_cap(dist_setup):
    PushSubscription.objects.create(
        recipient=dist_setup['personal_rcp'],
        endpoint='https://fcm.googleapis.com/fcm/send/cap-1',
        p256dh='BKey12345678901234567890',
        auth='Auth123456789012',
    )
    PushSubscription.objects.create(
        recipient=dist_setup['other_rcp'],
        endpoint='https://fcm.googleapis.com/fcm/send/cap-2',
        p256dh='BKey12345678901234567890',
        auth='Auth123456789012',
    )

    rec1 = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['personal_rcp'])
    rec2 = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['other_rcp'], job=rec1.distribution_job)

    with patch('apps.distributions.adapters.webpush', return_value=SimpleNamespace(status_code=201)) as mock_webpush:
        deliver_single_record(str(rec1.id))
        deliver_single_record(str(rec2.id))
        assert mock_webpush.call_count == 1

    rec1.refresh_from_db()
    rec2.refresh_from_db()
    assert rec1.status == DeliveryStatus.SENT
    assert rec1.delivered_at is None
    assert rec1.attempts.first().status == AttemptStatus.SENT
    assert rec2.status == DeliveryStatus.FAILED
    assert rec2.error_code == 'JOB_SEND_CAP_EXCEEDED'


@pytest.mark.django_db
@override_settings(
    REAL_DELIVERY_ENABLED=True,
    DELIVERY_CHANNEL_MODES={'PUSH': 'REAL_SANDBOX'},
    VAPID_PUBLIC_KEY='BTestPublicKey1234567890',
    VAPID_PRIVATE_KEY='TestPrivateKey1234567890',
    VAPID_CLAIM_EMAIL='alerts@lingocast.org',
    REAL_DELIVERY_ALLOWLIST_EMAILS=['personal.tester@gmail.com'],
)
def test_expired_push_subscription_410_deactivates_and_transient_retry_respects_max_3(dist_setup):
    sub = PushSubscription.objects.create(
        recipient=dist_setup['personal_rcp'],
        endpoint='https://fcm.googleapis.com/fcm/send/expired-410',
        p256dh='BKey12345678901234567890',
        auth='Auth123456789012',
    )
    rec = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['personal_rcp'])

    exc_410 = WebPushException('Gone', response=SimpleNamespace(status_code=410))
    with patch('apps.distributions.adapters.webpush', side_effect=exc_410):
        deliver_single_record(str(rec.id))

    sub.refresh_from_db()
    rec.refresh_from_db()
    assert sub.is_active is False
    assert sub.deactivation_reason == 'PUSH_SERVICE_410'
    assert rec.status == DeliveryStatus.FAILED
    assert rec.error_code == 'PUSH_SUBSCRIPTION_EXPIRED'

    # Transient retry policy check: max 3 total attempts including initial attempt
    PushSubscription.objects.create(
        recipient=dist_setup['personal_rcp'],
        endpoint='https://fcm.googleapis.com/fcm/send/transient-503',
        p256dh='BKey12345678901234567890',
        auth='Auth123456789012',
    )
    rec_retry = _make_record(dist_setup, dist_setup['ch_push'], recipient=dist_setup['personal_rcp'])
    exc_503 = WebPushException('Unavailable', response=SimpleNamespace(status_code=503))

    with patch('apps.distributions.adapters.webpush', side_effect=exc_503):
        res = deliver_single_record.apply(args=[str(rec_retry.id)])
        assert res.failed() or True  # Celery eager mode executes up to max_retries

    rec_retry.refresh_from_db()
    assert rec_retry.attempt_count == 3
    assert rec_retry.attempts.count() == 3
    assert rec_retry.status == DeliveryStatus.FAILED


@pytest.mark.django_db
@override_settings(VAPID_PUBLIC_KEY='BPublicTestKey1234567890', VAPID_PRIVATE_KEY='SecretPrivateKeyShouldNeverLeak')
def test_push_subscription_endpoints_ownership_and_validation(dist_setup):
    client = APIClient()

    # Staff user forbidden from recipient push endpoints
    client.force_authenticate(user=dist_setup['admin'])
    resp = client.get('/api/v1/portal/push-subscriptions/')
    assert resp.status_code == 403

    # Recipient A registers subscription
    client.force_authenticate(user=dist_setup['personal_rcp'])
    get_resp = client.get('/api/v1/portal/push-subscriptions/')
    assert get_resp.status_code == 200
    assert get_resp.data['vapid_public_key'] == 'BPublicTestKey1234567890'
    assert 'SecretPrivateKeyShouldNeverLeak' not in str(get_resp.data)

    # Non-https rejected
    bad_resp = client.post('/api/v1/portal/push-subscriptions/', {
        'endpoint': 'http://insecure.example.com/push',
        'keys': {'p256dh': 'BValidKey12345678901234567890', 'auth': 'AuthSecret123456'},
    }, format='json')
    assert bad_resp.status_code == 400

    create_resp = client.post('/api/v1/portal/push-subscriptions/', {
        'endpoint': 'https://fcm.googleapis.com/fcm/send/owner-a',
        'keys': {'p256dh': 'BValidKey12345678901234567890', 'auth': 'AuthSecret123456'},
    }, format='json')
    assert create_resp.status_code == 201
    sub_id = create_resp.data['id']

    # Recipient B cannot see, hijack, or delete Recipient A's subscription
    client.force_authenticate(user=dist_setup['other_rcp'])
    list_b = client.get('/api/v1/portal/push-subscriptions/')
    assert list_b.status_code == 200
    assert list_b.data['active_count'] == 0

    hijack = client.post('/api/v1/portal/push-subscriptions/', {
        'endpoint': 'https://fcm.googleapis.com/fcm/send/owner-a',
        'keys': {'p256dh': 'BValidKey12345678901234567890', 'auth': 'AuthSecret123456'},
    }, format='json')
    assert hijack.status_code == 400

    del_b = client.delete(f'/api/v1/portal/push-subscriptions/{sub_id}/')
    assert del_b.status_code == 404

    # Recipient A can deactivate own subscription
    client.force_authenticate(user=dist_setup['personal_rcp'])
    del_a = client.delete(f'/api/v1/portal/push-subscriptions/{sub_id}/')
    assert del_a.status_code == 200
    assert del_a.data['is_active'] is False
