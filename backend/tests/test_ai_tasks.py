import pytest
from unittest.mock import patch, MagicMock
from django.utils import timezone
from rest_framework import status
from apps.organizations.models import Organization, OrganizationMembership, StaffRole, MembershipStatus
from apps.authentication.models import StaffUser, Recipient
from apps.campaigns.models import Campaign, CampaignContent, CampaignAssignment, CampaignType, CampaignStatus
from apps.ai.models import AITask, AITaskStatus, AITaskType
from apps.ai.services import AIServiceClient, AITransientError, AIPermanentError
from apps.ai.tasks import execute_ai_task


@pytest.fixture
def org_setup(db):
    """Set up two organizations with admin, manager, specialist, and campaigns."""
    org1 = Organization.objects.create(name="Health Ministry", slug="health-min")
    org2 = Organization.objects.create(name="Education Dept", slug="edu-dept")

    admin_user = StaffUser.objects.create_user(email="admin@health.gov", password="Password123!", full_name="Dr. Admin")
    admin_mem = OrganizationMembership.objects.create(
        organization=org1,
        staff_user=admin_user,
        role=StaffRole.ORG_ADMIN,
        status=MembershipStatus.ACTIVE,
    )

    specialist_user = StaffUser.objects.create_user(email="specialist@health.gov", password="Password123!", full_name="Sam Specialist")
    specialist_mem = OrganizationMembership.objects.create(
        organization=org1,
        staff_user=specialist_user,
        role=StaffRole.COMMUNICATION_SPECIALIST,
        status=MembershipStatus.ACTIVE,
    )

    campaign1 = Campaign.objects.create(
        organization=org1,
        title="Pulse Polio 2026",
        description="National immunization drive.",
        objectives="100% booth coverage.",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=admin_mem,
    )

    campaign2 = Campaign.objects.create(
        organization=org1,
        title="Unassigned Campaign",
        description="Confidential internal initiative.",
        campaign_type=CampaignType.ORGANIZATIONAL,
        created_by_membership=admin_mem,
    )

    # Assign specialist to campaign1 ONLY
    CampaignAssignment.objects.create(campaign=campaign1, membership=specialist_mem)

    # Content for campaign1
    content1 = CampaignContent.objects.create(
        campaign=campaign1,
        language="en",
        subject="Polio Drive Reminder",
        content="Please bring children under 5 to nearest healthcare center.",
    )

    # Org2 campaign for tenancy tests
    org2_admin_user = StaffUser.objects.create_user(email="admin@edu.gov", password="Password123!", full_name="Edu Admin")
    org2_admin_mem = OrganizationMembership.objects.create(
        organization=org2,
        staff_user=org2_admin_user,
        role=StaffRole.ORG_ADMIN,
        status=MembershipStatus.ACTIVE,
    )
    campaign_org2 = Campaign.objects.create(
        organization=org2,
        title="School Literacy Drive",
        campaign_type=CampaignType.EDUCATIONAL,
        created_by_membership=org2_admin_mem,
    )

    return {
        'org1': org1,
        'org2': org2,
        'admin_user': admin_user,
        'admin_mem': admin_mem,
        'specialist_user': specialist_user,
        'specialist_mem': specialist_mem,
        'campaign1': campaign1,
        'campaign2': campaign2,
        'content1': content1,
        'campaign_org2': campaign_org2,
    }


def get_auth_headers(client, email, password="Password123!", org_id=None):
    """Authenticate and return headers including active org."""
    res = client.post('/api/v1/auth/token/', {'email': email, 'password': password})
    assert res.status_code == status.HTTP_200_OK
    token = res.data['access']
    headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'}
    if org_id:
        headers['HTTP_X_ORGANIZATION_ID'] = str(org_id)
    return headers


# ==============================================================================
# API & Authorization Tests
# ==============================================================================

def test_admin_can_create_ai_task(client, org_setup):
    """Org Admin can create AI content generation task."""
    headers = get_auth_headers(client, org_setup['admin_user'].email, org_id=org_setup['org1'].id)

    payload = {
        'campaign_id': str(org_setup['campaign1'].id),
        'task_type': 'CONTENT_GENERATION',
        'input_parameters': {
            'requested_content_type': 'ANNOUNCEMENT',
            'requested_language': 'en',
            'channel_type': 'EMAIL',
            'tone': 'informative',
        }
    }

    with patch('apps.ai.views.execute_ai_task.delay') as mock_delay:
        mock_delay.return_value = MagicMock(id='mock-celery-task-id-123')
        res = client.post('/api/v1/ai-tasks/', payload, format='json', **headers)

        assert res.status_code == status.HTTP_201_CREATED
        assert res.data['status'] == 'QUEUED'
        assert res.data['task_type'] == 'CONTENT_GENERATION'
        assert res.data['campaign_id'] == str(org_setup['campaign1'].id)

        task_id = res.data['id']
        task = AITask.objects.get(id=task_id)
        assert task.celery_task_id == 'mock-celery-task-id-123'
        assert task.status == AITaskStatus.QUEUED


def test_specialist_can_create_task_for_assigned_campaign(client, org_setup):
    """Communication Specialist can create AI task for campaigns assigned to them."""
    headers = get_auth_headers(client, org_setup['specialist_user'].email, org_id=org_setup['org1'].id)

    payload = {
        'campaign_id': str(org_setup['campaign1'].id),
        'task_type': 'CONTENT_GENERATION',
    }

    with patch('apps.ai.views.execute_ai_task.delay') as mock_delay:
        mock_delay.return_value = MagicMock(id='celery-123')
        res = client.post('/api/v1/ai-tasks/', payload, format='json', **headers)
        assert res.status_code == status.HTTP_201_CREATED


def test_specialist_forbidden_on_unassigned_campaign(client, org_setup):
    """Communication Specialist CANNOT create AI task for unassigned campaigns."""
    headers = get_auth_headers(client, org_setup['specialist_user'].email, org_id=org_setup['org1'].id)

    payload = {
        'campaign_id': str(org_setup['campaign2'].id),  # Unassigned campaign!
        'task_type': 'CONTENT_GENERATION',
    }

    res = client.post('/api/v1/ai-tasks/', payload, format='json', **headers)
    assert res.status_code == status.HTTP_403_FORBIDDEN
    assert "assigned to them" in str(res.data)


def test_cross_tenant_campaign_rejected(client, org_setup):
    """User cannot create AI task targeting a campaign belonging to another organization."""
    headers = get_auth_headers(client, org_setup['admin_user'].email, org_id=org_setup['org1'].id)

    payload = {
        'campaign_id': str(org_setup['campaign_org2'].id),  # Org2 campaign!
        'task_type': 'CONTENT_GENERATION',
    }

    res = client.post('/api/v1/ai-tasks/', payload, format='json', **headers)
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "campaign_id" in res.data.get('field_errors', res.data)


def test_recipient_token_forbidden(client, db):
    """Registered recipients cannot access or create AI tasks."""
    recipient = Recipient.objects.create(email="citizen@example.com")
    recipient.set_password("Password123!")
    recipient.save()

    res = client.post('/api/v1/auth/token/', {'email': 'citizen@example.com', 'password': 'Password123!'})
    token = res.data['access']
    headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'}

    res = client.post('/api/v1/ai-tasks/', {'campaign_id': '11111111-1111-1111-1111-111111111111'}, **headers)
    assert res.status_code == status.HTTP_403_FORBIDDEN


def test_idempotency_key_returns_existing_task(client, org_setup):
    """Resubmitting with the same idempotency key returns the existing task without duplicate Celery dispatch."""
    headers = get_auth_headers(client, org_setup['admin_user'].email, org_id=org_setup['org1'].id)

    payload = {
        'campaign_id': str(org_setup['campaign1'].id),
        'task_type': 'CONTENT_GENERATION',
        'idempotency_key': 'unique-client-req-key-abc',
    }

    with patch('apps.ai.views.execute_ai_task.delay') as mock_delay:
        mock_delay.return_value = MagicMock(id='celery-first-dispatch')
        res1 = client.post('/api/v1/ai-tasks/', payload, format='json', **headers)
        assert res1.status_code == status.HTTP_201_CREATED
        task1_id = res1.data['id']

    # Submit second time with identical key
    with patch('apps.ai.views.execute_ai_task.delay') as mock_delay:
        res2 = client.post('/api/v1/ai-tasks/', payload, format='json', **headers)
        assert res2.status_code == status.HTTP_200_OK
        assert res2.data['id'] == task1_id
        # Crucial: Celery delay must NOT have been called again!
        mock_delay.assert_not_called()


def test_status_polling_endpoint(client, org_setup):
    """GET /api/v1/ai-tasks/<id>/status/ returns safe status and hides secrets."""
    headers = get_auth_headers(client, org_setup['admin_user'].email, org_id=org_setup['org1'].id)

    task = AITask.objects.create(
        organization=org_setup['org1'],
        campaign=org_setup['campaign1'],
        created_by_membership=org_setup['admin_mem'],
        task_type=AITaskType.CONTENT_GENERATION,
        status=AITaskStatus.PROCESSING,
        started_at=timezone.now(),
    )

    res = client.get(f'/api/v1/ai-tasks/{task.id}/status/', **headers)
    assert res.status_code == status.HTTP_200_OK
    assert res.data['id'] == str(task.id)
    assert res.data['status'] == 'PROCESSING'
    assert 'error_detail' in res.data
    # Verify no internal secrets or tokens leaked
    assert 'X-Internal-Service-Key' not in str(res.data)
    assert 'INTERNAL_SERVICE_KEY' not in str(res.data)


# ==============================================================================
# Celery Worker Execution & Persistence Tests
# ==============================================================================

def test_execute_content_generation_success(org_setup):
    """Celery worker executes content generation and persists to CampaignContent."""
    task = AITask.objects.create(
        organization=org_setup['org1'],
        campaign=org_setup['campaign1'],
        created_by_membership=org_setup['admin_mem'],
        task_type=AITaskType.CONTENT_GENERATION,
        status=AITaskStatus.QUEUED,
        input_parameters={'requested_language': 'en', 'channel_type': 'EMAIL'},
    )

    mock_fastapi_result = {
        'subject': 'National Polio Immunization Day 2026',
        'body': 'Protect your child against polio. Visit your local booth this Sunday.',
        'output_language': 'en',
        'model': 'gemini-3.8-flash',
        'metadata': {'latency_ms': 150, 'is_mock': True},
    }

    with patch('apps.ai.tasks.AIServiceClient.generate_content', return_value=mock_fastapi_result):
        execute_ai_task(str(task.id))

    task.refresh_from_db()
    assert task.status == AITaskStatus.COMPLETED
    assert task.started_at is not None
    assert task.completed_at is not None
    assert task.campaign_content is not None

    # Verify CampaignContent persistence in Django ORM
    content = task.campaign_content
    assert content.campaign == org_setup['campaign1']
    assert content.subject == 'National Polio Immunization Day 2026'
    assert 'Protect your child against polio' in content.content
    assert content.content_status == 'GENERATED'


def test_execute_translation_success(org_setup):
    """Celery worker executes translation and creates translated CampaignContent variant."""
    task = AITask.objects.create(
        organization=org_setup['org1'],
        campaign=org_setup['campaign1'],
        campaign_content=org_setup['content1'],
        created_by_membership=org_setup['admin_mem'],
        task_type=AITaskType.TRANSLATION,
        status=AITaskStatus.QUEUED,
        input_parameters={
            'text': org_setup['content1'].content,
            'source_language': 'en',
            'target_language': 'hi',
            'subject_placeholder': 'पोलियो अभियान',
        },
    )

    mock_translation_result = {
        'original_text': org_setup['content1'].content,
        'translated_text': 'कृपया 5 वर्ष से कम उम्र के बच्चों को निकटतम स्वास्थ्य केंद्र में लाएं।',
        'source_language': 'en',
        'target_language': 'hi',
        'provider': 'google_cloud',
        'metadata': {'billable_characters': 64, 'cache_hit': False},
    }

    with patch('apps.ai.tasks.AIServiceClient.translate_content', return_value=mock_translation_result):
        execute_ai_task(str(task.id))

    task.refresh_from_db()
    assert task.status == AITaskStatus.COMPLETED

    # Verify created translated CampaignContent
    content = task.campaign_content
    assert content.language == 'hi'
    assert content.content == 'कृपया 5 वर्ष से कम उम्र के बच्चों को निकटतम स्वास्थ्य केंद्र में लाएं।'
    assert content.content_status == 'TRANSLATED'


def test_duplicate_celery_execution_is_idempotent(org_setup):
    """Re-executing an already COMPLETED Celery task does not duplicate campaign content."""
    task = AITask.objects.create(
        organization=org_setup['org1'],
        campaign=org_setup['campaign1'],
        created_by_membership=org_setup['admin_mem'],
        task_type=AITaskType.CONTENT_GENERATION,
        status=AITaskStatus.COMPLETED,
        campaign_content=org_setup['content1'],
    )

    initial_content_count = CampaignContent.objects.filter(campaign=org_setup['campaign1']).count()

    with patch('apps.ai.tasks.AIServiceClient.generate_content') as mock_call:
        execute_ai_task(str(task.id))
        # Ensure remote API was never called
        mock_call.assert_not_called()

    # Content count must not increase
    assert CampaignContent.objects.filter(campaign=org_setup['campaign1']).count() == initial_content_count


def test_permanent_error_fails_without_retry(org_setup):
    """Permanent error immediately transitions task to FAILED without scheduling retries."""
    task = AITask.objects.create(
        organization=org_setup['org1'],
        campaign=org_setup['campaign1'],
        created_by_membership=org_setup['admin_mem'],
        task_type=AITaskType.CONTENT_GENERATION,
        status=AITaskStatus.QUEUED,
    )

    with patch(
        'apps.ai.tasks.AIServiceClient.generate_content',
        side_effect=AIPermanentError("Validation failure: invalid parameters", status_code=400)
    ):
        execute_ai_task(str(task.id))

    task.refresh_from_db()
    assert task.status == AITaskStatus.FAILED
    assert "Validation failure" in task.error_detail
    assert task.retry_count == 0


def test_transient_error_exhaustion_marks_failed(org_setup):
    """When transient retries are exhausted, task transitions to FAILED with sanitized error."""
    task = AITask.objects.create(
        organization=org_setup['org1'],
        campaign=org_setup['campaign1'],
        created_by_membership=org_setup['admin_mem'],
        task_type=AITaskType.CONTENT_GENERATION,
        status=AITaskStatus.QUEUED,
        retry_count=2,  # Already attempted twice
        max_retries=3,
    )

    with patch(
        'apps.ai.tasks.AIServiceClient.generate_content',
        side_effect=AITransientError("Service unavailable", status_code=503)
    ):
        execute_ai_task(str(task.id))

    task.refresh_from_db()
    assert task.status == AITaskStatus.FAILED
    assert "Max retries exceeded" in task.error_detail
    assert task.retry_count == 3
