import pytest
from unittest.mock import patch
from apps.organizations.models import Organization, OrganizationMembership, StaffRole
from apps.authentication.models import StaffUser
from apps.campaigns.models import Campaign, CampaignContent, CampaignAssignment, CampaignType, CampaignStatus
from apps.ai.models import AITask, AITaskType, AITaskStatus
from apps.ai.tasks import execute_ai_task


@pytest.fixture
def org_and_users(db):
    org = Organization.objects.create(name="Public Health Dept")

    admin_user = StaffUser.objects.create_user(email="admin@phd.gov", password="password123", full_name="Admin User")
    admin_mem = OrganizationMembership.objects.create(organization=org, staff_user=admin_user, role=StaffRole.ORG_ADMIN)

    spec_user = StaffUser.objects.create_user(email="spec@phd.gov", password="password123", full_name="Spec User")
    spec_mem = OrganizationMembership.objects.create(organization=org, staff_user=spec_user, role=StaffRole.COMMUNICATION_SPECIALIST)

    campaign = Campaign.objects.create(
        organization=org,
        title="Dengue Prevention Campaign",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=admin_mem,
    )
    CampaignAssignment.objects.create(campaign=campaign, membership=spec_mem)

    content = CampaignContent.objects.create(
        campaign=campaign,
        language="en",
        subject="Prevent Dengue Today",
        content="Remove standing water around your home. Use mosquito repellent.",
        content_status="GENERATED",
    )

    return {
        "org": org,
        "admin_mem": admin_mem,
        "spec_mem": spec_mem,
        "campaign": campaign,
        "content": content,
    }


def get_auth_headers(client, email, password="password123", org_id=None):
    res = client.post('/api/v1/auth/token/', {'email': email, 'password': password})
    assert res.status_code == 200
    token = res.data['access']
    headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'}
    if org_id:
        headers['HTTP_X_ORGANIZATION_ID'] = str(org_id)
    return headers


def test_specialist_submit_and_admin_approve_workflow(client, org_and_users):
    """Specialist can submit for review; only Admin/Manager can approve."""
    content = org_and_users["content"]
    campaign = org_and_users["campaign"]
    spec_mem = org_and_users["spec_mem"]
    admin_mem = org_and_users["admin_mem"]
    org_id = org_and_users["org"].id

    # 1. Specialist submits content
    spec_headers = get_auth_headers(client, spec_mem.staff_user.email, org_id=org_id)
    res = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{content.id}/review/",
        {"action": "submit", "feedback": "Ready for manager review"},
        content_type="application/json",
        **spec_headers
    )
    assert res.status_code == 200
    content.refresh_from_db()
    assert content.approval_status == "PENDING_REVIEW"

    # 2. Specialist attempts to approve (MUST FAIL 403)
    res_forbidden = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{content.id}/review/",
        {"action": "approve"},
        content_type="application/json",
        **spec_headers
    )
    assert res_forbidden.status_code == 403

    # 3. Admin approves content (MUST SUCCEED 200)
    admin_headers = get_auth_headers(client, admin_mem.staff_user.email, org_id=org_id)
    res_approve = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{content.id}/review/",
        {"action": "approve", "feedback": "Looks great, approved."},
        content_type="application/json",
        **admin_headers
    )
    assert res_approve.status_code == 200
    content.refresh_from_db()
    assert content.approval_status == "APPROVED"
    assert content.approved_by_membership == admin_mem


@patch("apps.ai.services.AIServiceClient.validate_compliance")
def test_content_compliance_evaluation(mock_validate, client, org_and_users):
    """Verify content evaluation endpoint updates quality score and compliance status."""
    mock_validate.return_value = {
        "overall_quality_score": 92.5,
        "compliance_status": "PASSED",
        "readability_score": 78.0,
        "rule_violations": [],
        "suggested_revisions": [],
        "ai_recommendation": "RECOMMEND_APPROVAL"
    }

    content = org_and_users["content"]
    campaign = org_and_users["campaign"]
    admin_mem = org_and_users["admin_mem"]
    org_id = org_and_users["org"].id

    admin_headers = get_auth_headers(client, admin_mem.staff_user.email, org_id=org_id)
    res = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{content.id}/evaluate/",
        {"channel_type": "EMAIL"},
        content_type="application/json",
        **admin_headers
    )
    assert res.status_code == 200
    content.refresh_from_db()
    assert content.quality_score == 92.5
    assert content.compliance_status == "PASSED"



@patch("apps.ai.services.AIServiceClient.translate_content")
@patch("apps.ai.services.AIServiceClient.validate_compliance")
@patch("apps.ai.services.AIServiceClient.generate_content")
def test_multilingual_fanout_execution(mock_gen, mock_val, mock_trans, org_and_users):
    """Verify Celery task generates English and automatically fans out translations."""
    mock_gen.return_value = {
        "subject": "Dengue Alert",
        "body": "Protect your family from mosquito bites.",
        "output_language": "en",
        "model": "gemini-3.8-flash",
        "metadata": {"latency_ms": 100}
    }
    mock_val.return_value = {
        "overall_quality_score": 88.0,
        "compliance_status": "PASSED"
    }
    mock_trans.return_value = {
        "translated_text": "मच्छरों के काटने से अपने परिवार की रक्षा करें।",
        "provider": "google_cloud"
    }

    campaign = org_and_users["campaign"]
    admin_mem = org_and_users["admin_mem"]

    task = AITask.objects.create(
        organization=org_and_users["org"],
        campaign=campaign,
        created_by_membership=admin_mem,
        task_type=AITaskType.CONTENT_GENERATION,
        input_parameters={"target_languages": ["hi", "ta"]}
    )

    execute_ai_task(str(task.id))
    task.refresh_from_db()

    assert task.status == AITaskStatus.COMPLETED
    assert task.campaign_content is not None
    assert task.campaign_content.language == "en"

    # Verify translated variants created under campaign
    variants = CampaignContent.objects.filter(campaign=campaign, content_status="TRANSLATED")
    assert variants.count() >= 2
    languages = set(variants.values_list("language", flat=True))
    assert "hi" in languages
    assert "ta" in languages
