import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient
from apps.organizations.models import Organization, StaffRole, OrganizationMembership
from apps.authentication.models import StaffUser
from apps.segments.models import AudienceSegment
from apps.campaigns.models import Campaign, CampaignStatus, CampaignType, CampaignSegment, CampaignAssignment


@pytest.fixture
def api_client():
    return APIClient()


def get_auth_client(api_client, email, org_id):
    login_resp = api_client.post('/api/v1/auth/token/', {'email': email, 'password': 'Password123!'}, format='json')
    token = login_resp.json()['access']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}', HTTP_X_ORGANIZATION_ID=str(org_id))
    return api_client


@pytest.fixture
def org_and_staff(db):
    org_a = Organization.objects.create(name="Health Dept", slug="health-dept")
    org_b = Organization.objects.create(name="Transport Dept", slug="transport-dept")

    user_admin = StaffUser.objects.create_user(email="admin@health.gov", password="Password123!", full_name="Admin Health")
    user_manager = StaffUser.objects.create_user(email="manager@health.gov", password="Password123!", full_name="Manager Health")
    user_specialist = StaffUser.objects.create_user(email="specialist@health.gov", password="Password123!", full_name="Specialist Health")
    user_admin2 = StaffUser.objects.create_user(email="admin2@health.gov", password="Password123!", full_name="Admin2 Health")

    mem_admin = OrganizationMembership.objects.create(organization=org_a, staff_user=user_admin, role=StaffRole.ORG_ADMIN)
    mem_admin2 = OrganizationMembership.objects.create(organization=org_a, staff_user=user_admin2, role=StaffRole.ORG_ADMIN)
    mem_manager = OrganizationMembership.objects.create(organization=org_a, staff_user=user_manager, role=StaffRole.CAMPAIGN_MANAGER)
    mem_specialist = OrganizationMembership.objects.create(organization=org_a, staff_user=user_specialist, role=StaffRole.COMMUNICATION_SPECIALIST)

    user_b = StaffUser.objects.create_user(email="admin@transport.gov", password="Password123!", full_name="Admin Transport")
    mem_b = OrganizationMembership.objects.create(organization=org_b, staff_user=user_b, role=StaffRole.ORG_ADMIN)

    seg_a = AudienceSegment.objects.create(
        organization=org_a,
        name="Maharashtra Youth",
        criteria={"operator": "AND", "conditions": [{"field": "state", "operator": "iexact", "value": "Maharashtra"}]},
        created_by=user_manager
    )
    seg_b = AudienceSegment.objects.create(
        organization=org_b,
        name="Transport Commuters",
        criteria={"operator": "AND", "conditions": [{"field": "state", "operator": "iexact", "value": "Delhi"}]},
        created_by=user_b
    )

    return {
        "org_a": org_a,
        "org_b": org_b,
        "user_admin": user_admin,
        "user_admin2": user_admin2,
        "user_manager": user_manager,
        "user_specialist": user_specialist,
        "mem_admin": mem_admin,
        "mem_admin2": mem_admin2,
        "mem_manager": mem_manager,
        "mem_specialist": mem_specialist,
        "user_b": user_b,
        "mem_b": mem_b,
        "seg_a": seg_a,
        "seg_b": seg_b,
    }


@pytest.mark.django_db
def test_campaign_create_success(api_client, org_and_staff):
    data = org_and_staff
    client = get_auth_client(api_client, data["user_manager"].email, data["org_a"].id)

    now = timezone.now()
    response = client.post(
        "/api/v1/campaigns/",
        {
            "title": "Polio Awareness Drive 2026",
            "description": "Statewide rural immunization outreach",
            "campaign_type": "AWARENESS",
            "objectives": "Reach 50,000 parents across rural districts",
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=30)).isoformat(),
            "segment_ids": [str(data["seg_a"].id)],
        },
        format="json"
    )

    assert response.status_code == status.HTTP_201_CREATED
    campaign_id = response.data["id"]
    campaign = Campaign.objects.get(id=campaign_id)
    assert campaign.status == CampaignStatus.DRAFT
    assert campaign.organization == data["org_a"]
    assert campaign.created_by_membership == data["mem_manager"]
    assert campaign.segments.filter(id=data["seg_a"].id).exists()


@pytest.mark.django_db
def test_campaign_invalid_dates(api_client, org_and_staff):
    data = org_and_staff
    client = get_auth_client(api_client, data["user_manager"].email, data["org_a"].id)

    now = timezone.now()
    # ends_at earlier than starts_at
    response = client.post(
        "/api/v1/campaigns/",
        {
            "title": "Invalid Campaign",
            "campaign_type": "EMERGENCY",
            "starts_at": (now + timedelta(days=10)).isoformat(),
            "ends_at": (now + timedelta(days=2)).isoformat(),
        },
        format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    field_errors = response.data.get("field_errors", response.data)
    assert "ends_at" in field_errors


@pytest.mark.django_db
def test_campaign_cross_tenant_segment_rejected(api_client, org_and_staff):
    data = org_and_staff
    client = get_auth_client(api_client, data["user_manager"].email, data["org_a"].id)

    # Attempt to link segment from org_b into campaign for org_a
    response = client.post(
        "/api/v1/campaigns/",
        {
            "title": "Cross Tenant Campaign",
            "campaign_type": "EDUCATIONAL",
            "segment_ids": [str(data["seg_b"].id)],
        },
        format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    field_errors = response.data.get("field_errors", response.data)
    assert "segment_ids" in field_errors


@pytest.mark.django_db
def test_campaign_lifecycle_submit_and_approve(api_client, org_and_staff):
    data = org_and_staff

    # 1. Manager creates draft
    campaign = Campaign.objects.create(
        organization=data["org_a"],
        title="Dengue Alert",
        campaign_type=CampaignType.EMERGENCY,
        created_by_membership=data["mem_manager"],
        status=CampaignStatus.DRAFT
    )

    # 2. Manager submits for review
    client_mgr = get_auth_client(APIClient(), data["user_manager"].email, data["org_a"].id)
    res_sub = client_mgr.post(f"/api/v1/campaigns/{campaign.id}/submit/")
    assert res_sub.status_code == status.HTTP_200_OK
    campaign.refresh_from_db()
    assert campaign.status == CampaignStatus.IN_REVIEW

    # 3. Manager tries to approve -> Forbidden (only Org Admin can approve)
    res_mgr_appr = client_mgr.post(f"/api/v1/campaigns/{campaign.id}/approve/")
    assert res_mgr_appr.status_code == status.HTTP_403_FORBIDDEN

    # 4. Org Admin approves
    client_adm = get_auth_client(APIClient(), data["user_admin"].email, data["org_a"].id)
    res_adm_appr = client_adm.post(f"/api/v1/campaigns/{campaign.id}/approve/")
    assert res_adm_appr.status_code == status.HTTP_200_OK
    campaign.refresh_from_db()
    assert campaign.status == CampaignStatus.APPROVED
    assert campaign.approved_by_membership == data["mem_admin"]
    assert campaign.reviewed_at is not None


@pytest.mark.django_db
def test_campaign_lifecycle_reject_flow(api_client, org_and_staff):
    data = org_and_staff

    campaign = Campaign.objects.create(
        organization=data["org_a"],
        title="Flu Guidance",
        campaign_type=CampaignType.EDUCATIONAL,
        created_by_membership=data["mem_manager"],
        status=CampaignStatus.IN_REVIEW
    )

    # Org Admin rejects
    client_adm = get_auth_client(APIClient(), data["user_admin"].email, data["org_a"].id)
    res_rej = client_adm.post(
        f"/api/v1/campaigns/{campaign.id}/reject/",
        {"reason": "Targeting criteria too broad; narrow down by age."},
        format="json"
    )
    assert res_rej.status_code == status.HTTP_200_OK
    campaign.refresh_from_db()
    assert campaign.status == CampaignStatus.REJECTED
    assert "narrow down" in campaign.rejection_reason

    # Manager edits rejected campaign
    client_mgr = get_auth_client(APIClient(), data["user_manager"].email, data["org_a"].id)
    res_edit = client_mgr.patch(
        f"/api/v1/campaigns/{campaign.id}/",
        {"description": "Updated targeting criteria to narrow age range"},
        format="json"
    )
    assert res_edit.status_code == status.HTTP_200_OK

    # Manager re-submits
    res_resub = client_mgr.post(f"/api/v1/campaigns/{campaign.id}/submit/")
    assert res_resub.status_code == status.HTTP_200_OK
    campaign.refresh_from_db()
    assert campaign.status == CampaignStatus.IN_REVIEW


@pytest.mark.django_db
def test_communication_specialist_visibility_restricted(api_client, org_and_staff):
    data = org_and_staff

    camp1 = Campaign.objects.create(
        organization=data["org_a"],
        title="Assigned Campaign",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=data["mem_manager"],
        status=CampaignStatus.APPROVED
    )
    camp2 = Campaign.objects.create(
        organization=data["org_a"],
        title="Unassigned Campaign",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=data["mem_manager"],
        status=CampaignStatus.APPROVED
    )

    CampaignAssignment.objects.create(campaign=camp1, membership=data["mem_specialist"])

    client_spec = get_auth_client(api_client, data["user_specialist"].email, data["org_a"].id)
    res = client_spec.get("/api/v1/campaigns/")
    assert res.status_code == status.HTTP_200_OK
    results = res.data["results"]
    assert len(results) == 1
    assert results[0]["id"] == str(camp1.id)


@pytest.mark.django_db
def test_campaign_creator_self_approval_prevented_when_multiple_admins(api_client, org_and_staff):
    data = org_and_staff

    # Admin 1 creates campaign
    camp = Campaign.objects.create(
        organization=data["org_a"],
        title="Admin Created Campaign",
        campaign_type=CampaignType.ORGANIZATIONAL,
        created_by_membership=data["mem_admin"],
        status=CampaignStatus.IN_REVIEW
    )

    # Admin 1 attempts self-approval while Admin 2 exists
    client_adm1 = get_auth_client(APIClient(), data["user_admin"].email, data["org_a"].id)
    res = client_adm1.post(f"/api/v1/campaigns/{camp.id}/approve/")
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "creator cannot self-approve" in res.data["detail"]

    # Admin 2 approves -> success
    client_adm2 = get_auth_client(APIClient(), data["user_admin2"].email, data["org_a"].id)
    res2 = client_adm2.post(f"/api/v1/campaigns/{camp.id}/approve/")
    assert res2.status_code == status.HTTP_200_OK
    camp.refresh_from_db()
    assert camp.status == CampaignStatus.APPROVED
    assert camp.approved_by_membership == data["mem_admin2"]


@pytest.mark.django_db
def test_campaign_cross_tenant_isolation(api_client, org_and_staff):
    data = org_and_staff

    camp_a = Campaign.objects.create(
        organization=data["org_a"],
        title="Org A Private Campaign",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=data["mem_manager"],
        status=CampaignStatus.DRAFT
    )

    # User from Org B tries to read Org A campaign
    client_b = get_auth_client(api_client, data["user_b"].email, data["org_b"].id)
    res = client_b.get(f"/api/v1/campaigns/{camp_a.id}/")
    assert res.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_assignable_staff_and_inter_role_collaboration(api_client, org_and_staff):
    data = org_and_staff

    # Campaign Manager and Org Admin can list assignable staff; Specialist cannot
    client_mgr = get_auth_client(APIClient(), data["user_manager"].email, data["org_a"].id)
    mgr_staff_res = client_mgr.get("/api/v1/campaigns/assignable-staff/")
    assert mgr_staff_res.status_code == status.HTTP_200_OK
    returned_membership_ids = {str(m["membership_id"]) for m in mgr_staff_res.data}
    assert str(data["mem_specialist"].id) in returned_membership_ids

    client_spec = get_auth_client(APIClient(), data["user_specialist"].email, data["org_a"].id)
    spec_staff_res = client_spec.get("/api/v1/campaigns/assignable-staff/")
    assert spec_staff_res.status_code == status.HTTP_403_FORBIDDEN

    # Manager creates a campaign and assigns the specialist using membership_id
    camp = Campaign.objects.create(
        organization=data["org_a"],
        title="Inter-Role Collaboration Drive",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=data["mem_manager"],
        status=CampaignStatus.DRAFT,
    )
    assign_res = client_mgr.post(
        f"/api/v1/campaigns/{camp.id}/assignments/",
        {"membership_id": str(data["mem_specialist"].id)},
        format="json",
    )
    assert assign_res.status_code == status.HTTP_201_CREATED

    # Assigned specialist can see the campaign, create a variant, and edit it via PATCH
    list_res = client_spec.get("/api/v1/campaigns/")
    assert list_res.status_code == status.HTTP_200_OK
    assert any(c["id"] == str(camp.id) for c in list_res.data["results"])

    create_content_res = client_spec.post(
        f"/api/v1/campaigns/{camp.id}/contents/",
        {"language": "hi", "subject": "Initial Subject", "content": "Initial Hindi body"},
        format="json",
    )
    assert create_content_res.status_code == status.HTTP_201_CREATED
    content_id = create_content_res.data["id"]

    patch_res = client_spec.patch(
        f"/api/v1/campaigns/{camp.id}/contents/{content_id}/",
        {"subject": "Edited Subject", "content": "Edited Hindi body"},
        format="json",
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.data["subject"] == "Edited Subject"
    assert patch_res.data["content"] == "Edited Hindi body"
