from datetime import timedelta
import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from apps.authentication.models import StaffUser, Recipient
from apps.campaigns.models import Campaign, CampaignContent, ContentApprovalStatus, CampaignStatus
from apps.channels.models import Channel, DeliveryMediumCode
from apps.distributions.models import (
    DistributionJob,
    DistributionJobStatus,
    DeliveryRecord,
    DeliveryStatus,
    DeliveryAttempt,
    AttemptStatus,
)
from apps.engagement.models import (
    EngagementEvent,
    EngagementEventType,
    RecipientFeedback,
    FeedbackCategory,
    FeedbackAnalysis,
    FeedbackAnalysisStatus,
    FeedbackSentiment,
)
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
def test_stage4_analytics_metrics_integrity_channels_languages_and_sentiment():
    org_a = Organization.objects.create(name='Analytics Org A', slug='analytics-org-a')
    org_b = Organization.objects.create(name='Analytics Org B', slug='analytics-org-b')
    staff_a = StaffUser.objects.create_user(email='spec_an@example.org', full_name='Spec An', password='Password123!')
    staff_b = StaffUser.objects.create_user(email='admin_an_b@example.org', full_name='Admin B', password='Password123!')
    mem_a = OrganizationMembership.objects.create(organization=org_a, staff_user=staff_a, role=StaffRole.COMMUNICATION_SPECIALIST)
    OrganizationMembership.objects.create(organization=org_b, staff_user=staff_b, role=StaffRole.ORG_ADMIN)

    rec_1 = _create_recipient('an_rec1@example.org', 'Rec One', 'en')
    rec_2 = _create_recipient('an_rec2@example.org', 'Rec Two', 'hi')

    camp_1 = Campaign.objects.create(organization=org_a, title='Camp 1', status=CampaignStatus.RUNNING, created_by_membership=mem_a)
    camp_empty = Campaign.objects.create(organization=org_a, title='Empty Camp', status=CampaignStatus.DRAFT, created_by_membership=mem_a)

    c_en = CampaignContent.objects.create(campaign=camp_1, language='en', subject='S', content='B', approval_status=ContentApprovalStatus.APPROVED)
    c_hi = CampaignContent.objects.create(campaign=camp_1, language='hi', subject='S hi', content='B hi', approval_status=ContentApprovalStatus.APPROVED)

    ch_web, _ = Channel.objects.get_or_create(medium_code=DeliveryMediumCode.WEB_BROADCAST, defaults={'name': 'Web Broadcast', 'channel_type': 'DELIVERY_MEDIUM'})
    ch_email, _ = Channel.objects.get_or_create(medium_code=DeliveryMediumCode.EMAIL, defaults={'name': 'Email', 'channel_type': 'DELIVERY_MEDIUM'})

    job = DistributionJob.objects.create(organization=org_a, campaign=camp_1, status=DistributionJobStatus.PARTIALLY_FAILED)
    d1 = DeliveryRecord.objects.create(
        organization=org_a, campaign=camp_1, distribution_job=job, channel=ch_web,
        campaign_content=c_en, recipient=rec_1, delivered_language='en', status=DeliveryStatus.READ,
    )
    # Multiple retry attempts on d1 must NOT be counted as multiple deliveries
    DeliveryAttempt.objects.create(delivery_record=d1, attempt_number=1, status=AttemptStatus.FAILED)
    DeliveryAttempt.objects.create(delivery_record=d1, attempt_number=2, status=AttemptStatus.DELIVERED)

    d2 = DeliveryRecord.objects.create(
        organization=org_a, campaign=camp_1, distribution_job=job, channel=ch_email,
        campaign_content=c_hi, recipient=rec_2, delivered_language='hi', status=DeliveryStatus.DELIVERED,
    )
    d3 = DeliveryRecord.objects.create(
        organization=org_a, campaign=camp_1, distribution_job=job, channel=ch_email,
        campaign_content=c_en, recipient=rec_2, delivered_language='xx', status=DeliveryStatus.FAILED,
    )

    now = timezone.now()
    yesterday = now - timedelta(days=1)

    # Genuine OPEN on d1, CLICK on d1 (x2 clicks -> 1 unique click delivery), PARTICIPATION on d2
    e1 = EngagementEvent.objects.create(
        organization=org_a, campaign=camp_1, delivery_record=d1, channel=ch_web,
        recipient=rec_1, event_type=EngagementEventType.OPEN, occurred_at=yesterday,
    )
    EngagementEvent.objects.create(
        organization=org_a, campaign=camp_1, delivery_record=d1, channel=ch_web,
        recipient=rec_1, event_type=EngagementEventType.CLICK, occurred_at=now,
    )
    EngagementEvent.objects.create(
        organization=org_a, campaign=camp_1, delivery_record=d1, channel=ch_web,
        recipient=rec_1, event_type=EngagementEventType.CLICK, occurred_at=now,
    )
    EngagementEvent.objects.create(
        organization=org_a, campaign=camp_1, delivery_record=d2, channel=ch_email,
        recipient=rec_2, event_type=EngagementEventType.PARTICIPATION, occurred_at=now,
    )
    assert e1.id is not None

    # Feedback with COMPLETED (POSITIVE), PENDING, SKIPPED, FAILED
    fb1 = RecipientFeedback.objects.create(organization=org_a, campaign=camp_1, recipient=rec_1, category=FeedbackCategory.SUGGESTION, comment='Great', language='en')
    FeedbackAnalysis.objects.create(feedback=fb1, status=FeedbackAnalysisStatus.COMPLETED, sentiment_label=FeedbackSentiment.POSITIVE)

    fb2 = RecipientFeedback.objects.create(organization=org_a, campaign=camp_1, recipient=rec_2, category=FeedbackCategory.QUESTION, comment='When?', language='hi')
    FeedbackAnalysis.objects.create(feedback=fb2, status=FeedbackAnalysisStatus.PENDING)

    fb3 = RecipientFeedback.objects.create(organization=org_a, campaign=camp_1, recipient=rec_2, category=FeedbackCategory.GENERAL, comment='', language='hi')
    FeedbackAnalysis.objects.create(feedback=fb3, status=FeedbackAnalysisStatus.SKIPPED)

    fb4 = RecipientFeedback.objects.create(organization=org_a, campaign=camp_1, recipient=rec_1, category=FeedbackCategory.COMPLAINT, comment='Delayed', language='xx')
    FeedbackAnalysis.objects.create(feedback=fb4, status=FeedbackAnalysisStatus.FAILED)

    client_a = APIClient()
    client_a.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(staff_a)}', HTTP_X_ORGANIZATION_ID=str(org_a.id))

    res = client_a.get(f'/api/v1/campaigns/{camp_1.id}/analytics/')
    assert res.status_code == 200
    data = res.data

    # Delivery metrics: 3 records (d1 READ, d2 DELIVERED, d3 FAILED), attempts ignored
    assert data['delivery_metrics']['total_intended'] == 3
    assert data['delivery_metrics']['delivered_count'] == 2
    assert data['delivery_metrics']['failed_count'] == 1
    assert data['delivery_metrics']['pending_count'] == 0
    assert data['delivery_metrics']['delivery_success_rate'] == 66.67
    assert data['delivery_metrics']['denominator'] == 3

    # Engagement metrics: 4 events, 2 unique recipients, 1 unique open / 2 delivered = 50%, 1 unique click / 2 delivered = 50%
    assert data['engagement_metrics']['total_events'] == 4
    assert data['engagement_metrics']['unique_engaged_recipients'] == 2
    assert data['engagement_metrics']['opens'] == 1
    assert data['engagement_metrics']['clicks'] == 2
    assert data['engagement_metrics']['unique_clicks'] == 1
    assert data['engagement_metrics']['participations'] == 1
    assert data['engagement_metrics']['open_rate'] == 50.0
    assert data['engagement_metrics']['click_through_rate'] == 50.0
    assert len(data['engagement_trends']) == 2

    # Channel reach
    reach_by_med = {c['medium_code']: c for c in data['channel_reach']}
    assert reach_by_med['WEB_BROADCAST']['intended_count'] == 1
    assert reach_by_med['WEB_BROADCAST']['delivered_count'] == 1
    assert reach_by_med['EMAIL']['intended_count'] == 2
    assert reach_by_med['EMAIL']['delivered_count'] == 1
    assert reach_by_med['EMAIL']['failed_count'] == 1

    # Language breakdown (includes 'unknown' for empty language)
    langs = {l['language']: l for l in data['language_analytics']['items']}
    assert langs['en']['intended_deliveries'] == 1
    assert langs['hi']['feedback_count'] == 2
    assert langs['unknown']['intended_deliveries'] == 1
    assert langs['unknown']['feedback_count'] == 1

    # Sentiment breakdown separates completed vs pending/skipped/failed
    sent = data['feedback_sentiment']['sentiment']
    assert data['feedback_sentiment']['total_feedback'] == 4
    assert sent['completed_count'] == 1
    assert sent['positive'] == 1
    assert sent['neutral'] == 0
    assert sent['negative'] == 0
    assert sent['pending'] == 1
    assert sent['skipped'] == 1
    assert sent['failed'] == 1
    assert sent['coverage_pct'] == 25.0

    # Date filtering (only today -> excludes yesterday's OPEN event)
    today_str = now.date().isoformat()
    res_today = client_a.get(f'/api/v1/engagement/analytics/?campaign_id={camp_1.id}&start_date={today_str}&end_date={today_str}')
    assert res_today.status_code == 200
    assert res_today.data['engagement_metrics']['opens'] == 0
    assert res_today.data['engagement_metrics']['clicks'] == 2

    # Empty campaign handles zero denominators cleanly
    res_empty = client_a.get(f'/api/v1/campaigns/{camp_empty.id}/analytics/')
    assert res_empty.status_code == 200
    assert res_empty.data['delivery_metrics']['delivery_success_rate'] == 0.0
    assert res_empty.data['engagement_metrics']['open_rate'] == 0.0
    assert res_empty.data['engagement_metrics']['click_through_rate'] == 0.0
    assert res_empty.data['feedback_sentiment']['sentiment']['coverage_pct'] == 0.0


@pytest.mark.django_db
def test_stage4_analytics_security_rbac_and_invalid_filters():
    org_a = Organization.objects.create(name='Sec Org A', slug='sec-org-a-an')
    org_b = Organization.objects.create(name='Sec Org B', slug='sec-org-b-an')
    staff_a = StaffUser.objects.create_user(email='sec_a@example.org', full_name='Sec A', password='Password123!')
    staff_b = StaffUser.objects.create_user(email='sec_b@example.org', full_name='Sec B', password='Password123!')
    mem_a = OrganizationMembership.objects.create(organization=org_a, staff_user=staff_a, role=StaffRole.ORG_ADMIN)
    OrganizationMembership.objects.create(organization=org_b, staff_user=staff_b, role=StaffRole.ORG_ADMIN)
    camp_a = Campaign.objects.create(organization=org_a, title='Secret Camp', status=CampaignStatus.RUNNING, created_by_membership=mem_a)
    rec = _create_recipient('sec_rec@example.org', 'Sec Rec')

    # Recipient rejected (403)
    rec_client = APIClient()
    rec_client.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(rec)}')
    assert rec_client.get('/api/v1/engagement/analytics/').status_code == 403
    assert rec_client.get(f'/api/v1/campaigns/{camp_a.id}/analytics/').status_code == 403

    # Org B staff cannot query Org A campaign analytics (404)
    client_b = APIClient()
    client_b.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(staff_b)}', HTTP_X_ORGANIZATION_ID=str(org_b.id))
    assert client_b.get(f'/api/v1/campaigns/{camp_a.id}/analytics/').status_code == 404
    assert client_b.get(f'/api/v1/engagement/analytics/?campaign_id={camp_a.id}').status_code == 404

    # Invalid date formats and inverted date range rejected (400)
    client_a = APIClient()
    client_a.credentials(HTTP_AUTHORIZATION=f'Bearer {_token_for_user(staff_a)}', HTTP_X_ORGANIZATION_ID=str(org_a.id))
    assert client_a.get('/api/v1/engagement/analytics/?start_date=not-a-date').status_code == 400
    assert client_a.get('/api/v1/engagement/analytics/?start_date=2026-12-10&end_date=2026-12-01').status_code == 400
