import uuid
from unittest.mock import patch
import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from apps.ai.services import AITransientError, AIPermanentError
from apps.audience.models import AudienceRecord
from apps.authentication.models import StaffUser, Recipient
from apps.campaigns.models import Campaign, CampaignContent, ContentApprovalStatus, CampaignStatus
from apps.channels.models import Channel, DeliveryMediumCode
from apps.distributions.models import DistributionJob, DistributionJobStatus, DeliveryRecord, DeliveryStatus
from apps.engagement.models import (
    EngagementEvent,
    EngagementEventType,
    RecipientFeedback,
    FeedbackCategory,
    FeedbackAnalysis,
    FeedbackAnalysisStatus,
    FeedbackSentiment,
)
from apps.engagement.tasks import analyze_feedback_sentiment
from apps.organizations.models import Organization, OrganizationMembership, StaffRole


def _token_for_user(user):
    refresh = RefreshToken.for_user(user)
    refresh['actor_type'] = user.actor_type
    return str(refresh.access_token)


def _create_recipient(email, full_name, preferred_language='en'):
    rec = Recipient(email=email, full_name=full_name, preferred_language=preferred_language)
    rec.set_password('Password123!')
    rec.save()
    return rec


@pytest.mark.django_db
def test_engagement_event_creation_dedup_and_ownership():
    org_a = Organization.objects.create(name='Health Dept A', slug='health-a-eng')
    staff = StaffUser.objects.create_user(email='staff_eng@example.org', full_name='Staff Eng', password='Password123!')
    membership = OrganizationMembership.objects.create(organization=org_a, staff_user=staff, role=StaffRole.ORG_ADMIN)
    rec_1 = _create_recipient('citizen1@example.org', 'Citizen One')
    rec_2 = _create_recipient('citizen2@example.org', 'Citizen Two')
    campaign = Campaign.objects.create(organization=org_a, title='Flu Drive', status=CampaignStatus.RUNNING, created_by_membership=membership)
    content = CampaignContent.objects.create(
        campaign=campaign,
        language='en',
        subject='Flu Shot',
        content='Get your flu shot.',
        approval_status=ContentApprovalStatus.APPROVED,
    )
    channel, _ = Channel.objects.get_or_create(
        medium_code=DeliveryMediumCode.WEB_BROADCAST,
        defaults={'name': 'Web Broadcast', 'channel_type': 'DELIVERY_MEDIUM'},
    )
    job = DistributionJob.objects.create(organization=org_a, campaign=campaign, status=DistributionJobStatus.COMPLETED)
    delivery = DeliveryRecord.objects.create(
        organization=org_a,
        campaign=campaign,
        distribution_job=job,
        channel=channel,
        campaign_content=content,
        recipient=rec_1,
        status=DeliveryStatus.DELIVERED,
    )

    client_1 = APIClient()
    client_1.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(rec_1)}')

    # Invalid event_type rejected server-side
    bad_res = client_1.post('/api/v1/portal/engagement/', {'event_type': 'INVALID_TYPE', 'delivery_id': str(delivery.id)}, format='json')
    assert bad_res.status_code == 400

    # Valid CLICK with dedup_key
    res1 = client_1.post(
        '/api/v1/portal/engagement/',
        {
            'event_type': EngagementEventType.CLICK,
            'delivery_id': str(delivery.id),
            'dedup_key': 'click-cta-1',
            'metadata': {'target_label': 'Schedule', 'channel_medium': 'WEB_BROADCAST'},
        },
        format='json',
    )
    assert res1.status_code == 201
    assert res1.data['event_type'] == 'CLICK'

    # Duplicate submission with same dedup_key returns 200 without creating a second row
    res2 = client_1.post(
        '/api/v1/portal/engagement/',
        {'event_type': EngagementEventType.CLICK, 'delivery_id': str(delivery.id), 'dedup_key': 'click-cta-1'},
        format='json',
    )
    assert res2.status_code == 200
    assert EngagementEvent.objects.filter(recipient=rec_1, dedup_key='click-cta-1').count() == 1

    # Recipient 2 cannot record engagement against Recipient 1's delivery
    client_2 = APIClient()
    client_2.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(rec_2)}')
    forbid_res = client_2.post(
        '/api/v1/portal/engagement/',
        {'event_type': EngagementEventType.VIEW, 'delivery_id': str(delivery.id)},
        format='json',
    )
    assert forbid_res.status_code == 404

    # Recipient 2 cannot record engagement against an un-entitled campaign
    forbid_camp = client_2.post(
        '/api/v1/portal/engagement/',
        {'event_type': EngagementEventType.PARTICIPATION, 'campaign_id': str(campaign.id)},
        format='json',
    )
    assert forbid_camp.status_code == 403

    # Mark communication as read unifies with OPEN EngagementEvent without duplicating
    read_res = client_1.post(f'/api/v1/portal/communications/{delivery.id}/read/')
    assert read_res.status_code == 200
    assert EngagementEvent.objects.filter(recipient=rec_1, event_type=EngagementEventType.OPEN, delivery_record=delivery).count() == 1
    client_1.post(f'/api/v1/portal/communications/{delivery.id}/read/')
    assert EngagementEvent.objects.filter(recipient=rec_1, event_type=EngagementEventType.OPEN, delivery_record=delivery).count() == 1

    # Stage 3 stabilization: PARTICIPATION acknowledgement persists on GET /portal/communications/ and is isolated per recipient
    ack_res = client_1.post(
        '/api/v1/portal/engagement/',
        {'event_type': EngagementEventType.PARTICIPATION, 'delivery_id': str(delivery.id), 'dedup_key': f'participate:{delivery.id}'},
        format='json',
    )
    assert ack_res.status_code == 201
    # Repeated acknowledgement is idempotent
    ack_dup = client_1.post(
        '/api/v1/portal/engagement/',
        {'event_type': EngagementEventType.PARTICIPATION, 'delivery_id': str(delivery.id), 'dedup_key': f'participate:{delivery.id}'},
        format='json',
    )
    assert ack_dup.status_code == 200
    assert EngagementEvent.objects.filter(recipient=rec_1, event_type=EngagementEventType.PARTICIPATION, delivery_record=delivery).count() == 1

    comms_1 = client_1.get('/api/v1/portal/communications/')
    assert comms_1.status_code == 200
    assert comms_1.data['results'][0]['is_acknowledged'] is True

    # Other recipient gets their own delivery and sees is_acknowledged=False
    delivery_2 = DeliveryRecord.objects.create(
        organization=org_a,
        campaign=campaign,
        distribution_job=job,
        channel=channel,
        campaign_content=content,
        recipient=rec_2,
        status=DeliveryStatus.DELIVERED,
    )
    comms_2 = client_2.get('/api/v1/portal/communications/')
    assert comms_2.status_code == 200
    assert len(comms_2.data['results']) == 1
    assert comms_2.data['results'][0]['id'] == str(delivery_2.id)
    assert comms_2.data['results'][0]['is_acknowledged'] is False


@pytest.mark.django_db
def test_feedback_submission_consistency_idempotency_and_tenant_isolation():
    org_a = Organization.objects.create(name='Dept A', slug='dept-a-fb')
    org_b = Organization.objects.create(name='Dept B', slug='dept-b-fb')
    staff_a = StaffUser.objects.create_user(email='spec_a@example.org', full_name='Spec A', password='Password123!')
    staff_b = StaffUser.objects.create_user(email='admin_b@example.org', full_name='Admin B', password='Password123!')
    mem_a = OrganizationMembership.objects.create(organization=org_a, staff_user=staff_a, role=StaffRole.COMMUNICATION_SPECIALIST)
    OrganizationMembership.objects.create(organization=org_b, staff_user=staff_b, role=StaffRole.ORG_ADMIN)

    rec = _create_recipient('citizen_fb@example.org', 'Citizen FB', preferred_language='hi')
    other_rec = _create_recipient('other_fb@example.org', 'Other FB')

    camp_a = Campaign.objects.create(organization=org_a, title='Clean Water', status=CampaignStatus.RUNNING, created_by_membership=mem_a)
    camp_other = Campaign.objects.create(organization=org_a, title='Other Camp', status=CampaignStatus.RUNNING, created_by_membership=mem_a)
    content = CampaignContent.objects.create(campaign=camp_a, language='hi', subject='Water', content='Boil water.', approval_status=ContentApprovalStatus.APPROVED)
    channel, _ = Channel.objects.get_or_create(medium_code=DeliveryMediumCode.WEB_BROADCAST, defaults={'name': 'Web Broadcast', 'channel_type': 'DELIVERY_MEDIUM'})
    job = DistributionJob.objects.create(organization=org_a, campaign=camp_a, status=DistributionJobStatus.COMPLETED)
    aud = AudienceRecord.objects.create(organization=org_a, email=rec.email, full_name=rec.full_name, recipient=rec)
    delivery = DeliveryRecord.objects.create(
        organization=org_a,
        campaign=camp_a,
        distribution_job=job,
        channel=channel,
        campaign_content=content,
        audience_record=aud,
        recipient=rec,
        status=DeliveryStatus.DELIVERED,
    )

    rec_client = APIClient()
    rec_client.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(rec)}')

    # Mismatched delivery_id and campaign_id rejected
    mismatch = rec_client.post(
        '/api/v1/portal/feedback/',
        {
            'category': FeedbackCategory.QUESTION,
            'comment': 'When is the next camp?',
            'delivery_id': str(delivery.id),
            'campaign_id': str(camp_other.id),
        },
        format='json',
    )
    assert mismatch.status_code == 400

    # Length > 2000 rejected
    too_long = rec_client.post(
        '/api/v1/portal/feedback/',
        {'category': FeedbackCategory.GENERAL, 'delivery_id': str(delivery.id), 'comment': 'x' * 2001},
        format='json',
    )
    assert too_long.status_code == 400

    # Valid submission with client_submission_id triggers on_commit task dispatch
    with patch('apps.engagement.views._enqueue_feedback_analysis') as mock_enqueue:
        with pytest.MonkeyPatch().context():
            res = rec_client.post(
                '/api/v1/portal/feedback/',
                {
                    'category': FeedbackCategory.SUGGESTION,
                    'delivery_id': str(delivery.id),
                    'comment': 'This health alert was very helpful for our family.',
                    'client_submission_id': 'sub-uuid-1',
                },
                format='json',
            )
            assert res.status_code == 201
            assert res.data['category'] == 'SUGGESTION'
            assert res.data['language'] == 'hi'
            assert res.data['analysis']['status'] == FeedbackAnalysisStatus.PENDING

            # Duplicate submission returns 200 with same feedback
            dup_res = rec_client.post(
                '/api/v1/portal/feedback/',
                {
                    'category': FeedbackCategory.SUGGESTION,
                    'delivery_id': str(delivery.id),
                    'comment': 'This health alert was very helpful for our family.',
                    'client_submission_id': 'sub-uuid-1',
                },
                format='json',
            )
            assert dup_res.status_code == 200
            assert dup_res.data['id'] == res.data['id']
            assert RecipientFeedback.objects.filter(recipient=rec).count() == 1
            # Also auto-recorded RESPONSE EngagementEvent
            assert EngagementEvent.objects.filter(recipient=rec, event_type=EngagementEventType.RESPONSE).count() == 1

    feedback_id = res.data['id']

    # Other recipient cannot view feedback detail or submit against rec's delivery
    other_client = APIClient()
    other_client.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(other_rec)}')
    assert other_client.get(f'/api/v1/portal/feedback/{feedback_id}/').status_code == 404
    assert other_client.post(
        '/api/v1/portal/feedback/',
        {'category': FeedbackCategory.COMPLAINT, 'delivery_id': str(delivery.id), 'comment': 'Unauthorized'},
        format='json',
    ).status_code == 404

    # Staff from Org B cannot access Org A campaign feedback or engagement
    staff_b_client = APIClient()
    staff_b_client.credentials(
        HTTP_AUTHORIZATION=f'Bearer {_token_for_user(staff_b)}',
        HTTP_X_ORGANIZATION_ID=str(org_b.id),
    )
    assert staff_b_client.get(f'/api/v1/campaigns/{camp_a.id}/feedback/').status_code == 404
    assert staff_b_client.get(f'/api/v1/campaigns/{camp_a.id}/engagement/').status_code == 404
    assert staff_b_client.post(f'/api/v1/engagement/feedback/{feedback_id}/analyze/').status_code == 404

    # Staff Specialist from Org A can read feedback & engagement, but cannot re-analyze (Manager/Admin only)
    staff_a_client = APIClient()
    staff_a_client.credentials(
        HTTP_AUTHORIZATION=f'Bearer {_token_for_user(staff_a)}',
        HTTP_X_ORGANIZATION_ID=str(org_a.id),
    )
    list_fb = staff_a_client.get(f'/api/v1/campaigns/{camp_a.id}/feedback/')
    assert list_fb.status_code == 200
    assert list_fb.data['count'] == 1
    assert staff_a_client.get(f'/api/v1/campaigns/{camp_a.id}/engagement/').status_code == 200
    assert staff_a_client.post(f'/api/v1/engagement/feedback/{feedback_id}/analyze/').status_code == 403


@pytest.mark.django_db
def test_celery_sentiment_analysis_success_dedup_empty_and_failures():
    org = Organization.objects.create(name='AI Test Org', slug='ai-test-eng')
    staff = StaffUser.objects.create_user(email='staff_ai@example.org', full_name='Staff AI', password='Password123!')
    membership = OrganizationMembership.objects.create(organization=org, staff_user=staff, role=StaffRole.ORG_ADMIN)
    rec = _create_recipient('pii_secret@example.org', 'Secret Citizen Name')
    campaign = Campaign.objects.create(organization=org, title='Vaccination', status=CampaignStatus.RUNNING, created_by_membership=membership)

    fb_pos = RecipientFeedback.objects.create(
        organization=org,
        campaign=campaign,
        recipient=rec,
        category=FeedbackCategory.GENERAL,
        comment='Great health support and safe vaccination camp!',
        language='en',
    )
    FeedbackAnalysis.objects.create(feedback=fb_pos, status=FeedbackAnalysisStatus.PENDING)

    with patch('apps.engagement.tasks.AIServiceClient.analyze_sentiment') as mock_ai:
        mock_ai.return_value = {
            'sentiment': 'POSITIVE',
            'sentiment_score': 0.6,
            'detected_tone': 'empathetic',
            'urgency_level': 'LOW',
            'reading_ease_score': 72.0,
            'reading_level': 'High School',
        }
        analyze_feedback_sentiment(str(fb_pos.id))
        # Verify PII was NOT sent to FastAPI
        sent_payload = mock_ai.call_args[0][0]
        assert set(sent_payload.keys()) == {'text', 'language'}
        assert 'pii_secret@example.org' not in sent_payload['text']
        assert 'Secret Citizen Name' not in sent_payload['text']

        fb_pos.refresh_from_db()
        assert fb_pos.analysis.status == FeedbackAnalysisStatus.COMPLETED
        assert fb_pos.analysis.sentiment_label == FeedbackSentiment.POSITIVE
        assert fb_pos.analysis.sentiment_score == 0.6

        # Re-running unchanged feedback without force=True skips duplicate AI call
        analyze_feedback_sentiment(str(fb_pos.id))
        assert mock_ai.call_count == 1

        # With force=True it re-runs
        analyze_feedback_sentiment(str(fb_pos.id), force=True)
        assert mock_ai.call_count == 2

    # Empty comment marks SKIPPED without calling AI
    fb_empty = RecipientFeedback.objects.create(
        organization=org,
        campaign=campaign,
        recipient=rec,
        category=FeedbackCategory.QUESTION,
        comment='',
        language='en',
    )
    FeedbackAnalysis.objects.create(feedback=fb_empty, status=FeedbackAnalysisStatus.PENDING)
    with patch('apps.engagement.tasks.AIServiceClient.analyze_sentiment') as mock_ai_empty:
        analyze_feedback_sentiment(str(fb_empty.id))
        mock_ai_empty.assert_not_called()
        fb_empty.refresh_from_db()
        assert fb_empty.analysis.status == FeedbackAnalysisStatus.SKIPPED

    # Permanent AI failure does not lose RecipientFeedback
    fb_fail = RecipientFeedback.objects.create(
        organization=org,
        campaign=campaign,
        recipient=rec,
        category=FeedbackCategory.COMPLAINT,
        comment='Emergency flood hazard warning was delayed.',
        language='en',
    )
    FeedbackAnalysis.objects.create(feedback=fb_fail, status=FeedbackAnalysisStatus.PENDING)
    with patch('apps.engagement.tasks.AIServiceClient.analyze_sentiment', side_effect=AIPermanentError('AI service down')):
        analyze_feedback_sentiment(str(fb_fail.id))
        fb_fail.refresh_from_db()
        assert fb_fail.analysis.status == FeedbackAnalysisStatus.FAILED
        assert 'AI service down' in fb_fail.analysis.error_message
        assert RecipientFeedback.objects.filter(id=fb_fail.id).exists()

    # Transient AI failure triggers retry (or FAILED when retries exhausted)
    with patch('apps.engagement.tasks.AIServiceClient.analyze_sentiment', side_effect=AITransientError('Timeout', status_code=504)):
        with pytest.raises(Exception):
            analyze_feedback_sentiment.apply(args=[str(fb_fail.id)], throw=True)
        assert RecipientFeedback.objects.filter(id=fb_fail.id).exists()
