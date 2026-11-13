import pytest
from datetime import timedelta
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient
from apps.organizations.models import Organization, StaffRole, OrganizationMembership, MembershipStatus
from apps.authentication.models import StaffUser, Recipient
from apps.audience.models import AudienceRecord
from apps.segments.models import AudienceSegment
from apps.campaigns.models import Campaign, CampaignStatus, CampaignType, CampaignContent, CampaignTemplate, CampaignAssignment
from apps.templates.models import CommunicationTemplate


@pytest.fixture
def api_client():
    return APIClient()


def get_token(api_client, email, password='Password123!'):
    resp = api_client.post('/api/v1/auth/token/', {'email': email, 'password': password}, format='json')
    assert resp.status_code == status.HTTP_200_OK, resp.data
    return resp.json()['access']


def auth_client_for(email, org_id=None):
    client = APIClient()
    token = get_token(client, email)
    headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'}
    if org_id:
        headers['HTTP_X_ORGANIZATION_ID'] = str(org_id)
    client.credentials(**headers)
    return client


@pytest.mark.django_db
def test_m1_complete_end_to_end_journey(api_client):
    """
    Milestone 1 Complete User Journey Integration Test:
    1. Multi-tenant Org setup with Administrator, Campaign Manager, and Specialist.
    2. Recipient public registration and distinct authentication.
    3. Audience record management and bulk CSV import.
    4. Audience segmentation with server-side evaluator.
    5. Campaign planning targeting saved segment.
    6. Specialist assignment to campaign.
    7. Manager submits campaign -> Admin reviews & approves.
    8. Communication template creation with dynamic placeholders & safe preview.
    9. Template selection into campaign -> independent content copy.
    10. Proof of content immutability when source template is updated.
    11. Recipient security boundary: staff endpoints are strictly 403 Forbidden.
    12. Cross-tenant isolation: Second org cannot access or leak tenant data.
    """
    # -------------------------------------------------------------
    # STEP 1: Organizations & Staff Provisioning
    # -------------------------------------------------------------
    org_health = Organization.objects.create(name="Maharashtra Health Mission", slug="mh-health")
    org_edu = Organization.objects.create(name="Karnataka Education Board", slug="ka-edu")

    admin = StaffUser.objects.create_user(email="admin@mh-health.gov", password="Password123!", full_name="Dr. Sunita Rao")
    manager = StaffUser.objects.create_user(email="manager@mh-health.gov", password="Password123!", full_name="Aarav Sharma")
    specialist = StaffUser.objects.create_user(email="spec@mh-health.gov", password="Password123!", full_name="Priya Patel")

    mem_admin = OrganizationMembership.objects.create(organization=org_health, staff_user=admin, role=StaffRole.ORG_ADMIN)
    mem_mgr = OrganizationMembership.objects.create(organization=org_health, staff_user=manager, role=StaffRole.CAMPAIGN_MANAGER)
    mem_spec = OrganizationMembership.objects.create(organization=org_health, staff_user=specialist, role=StaffRole.COMMUNICATION_SPECIALIST)

    user_edu = StaffUser.objects.create_user(email="admin@ka-edu.gov", password="Password123!", full_name="Ramesh Hegde")
    mem_edu = OrganizationMembership.objects.create(organization=org_edu, staff_user=user_edu, role=StaffRole.ORG_ADMIN)

    # -------------------------------------------------------------
    # STEP 2: Public Recipient Registration & Verification
    # -------------------------------------------------------------
    reg_resp = api_client.post('/api/v1/auth/register/', {
        'email': 'citizen.vikram@example.com',
        'password': 'Password123!',
        'full_name': 'Vikram Seth',
        'phone': '+919876543210',
        'preferred_language': 'Hindi',
    }, format='json')
    assert reg_resp.status_code == status.HTTP_201_CREATED
    assert reg_resp.data['actor_type'] == 'recipient'
    recipient_token = reg_resp.data['access']

    # -------------------------------------------------------------
    # STEP 3: Audience Management & CSV Bulk Ingestion
    # -------------------------------------------------------------
    client_mgr = auth_client_for('manager@mh-health.gov', org_health.id)

    # Direct contact creation
    aud1_resp = client_mgr.post('/api/v1/audience/', {
        'full_name': 'Kavita Joshi',
        'email': 'kavita@example.com',
        'phone': '+919811223344',
        'age': 29,
        'gender': 'Female',
        'preferred_language': 'Hindi',
        'state': 'Maharashtra',
        'district': 'Pune',
        'city': 'Pune',
        'is_active': True,
    }, format='json')
    assert aud1_resp.status_code == status.HTTP_201_CREATED

    # CSV Import with duplicate prevention & recipient auto-linking
    csv_payload = (
        "full_name,email,phone,age,gender,preferred_language,state,city\n"
        "Vikram Seth,citizen.vikram@example.com,+919876543210,34,Male,Hindi,Maharashtra,Mumbai\n"
        "Meera Patil,meera@example.com,+919899001122,22,Female,Marathi,Maharashtra,Nagpur\n"
    )
    import_resp = client_mgr.post('/api/v1/audience/import/', {
        'csv_data': csv_payload
    }, format='json')
    assert import_resp.status_code == status.HTTP_200_OK
    assert import_resp.data['created_count'] == 2
    assert import_resp.data['linked_count'] == 1

    # -------------------------------------------------------------
    # STEP 4: Audience Segmentation & Server-Side Evaluator
    # -------------------------------------------------------------
    # Preview query: Hindi speakers in Maharashtra (Kavita & Vikram -> 2)
    preview_resp = client_mgr.post('/api/v1/segments/preview/', {
        'criteria': {
            'operator': 'AND',
            'conditions': [
                {'field': 'state', 'operator': 'iexact', 'value': 'Maharashtra'},
                {'field': 'preferred_language', 'operator': 'iexact', 'value': 'Hindi'},
            ]
        }
    }, format='json')
    assert preview_resp.status_code == status.HTTP_200_OK
    assert preview_resp.data['matching_count'] == 2

    # Save audience segment
    seg_resp = client_mgr.post('/api/v1/segments/', {
        'name': 'Maharashtra Hindi Speaking Residents',
        'description': 'Targeted cohort for Hindi public health drives',
        'criteria': {
            'operator': 'AND',
            'conditions': [
                {'field': 'state', 'operator': 'iexact', 'value': 'Maharashtra'},
                {'field': 'preferred_language', 'operator': 'iexact', 'value': 'Hindi'},
            ]
        }
    }, format='json')
    assert seg_resp.status_code == status.HTTP_201_CREATED
    segment_id = seg_resp.data['id']

    # -------------------------------------------------------------
    # STEP 5 & 6: Campaign Planning & Specialist Assignment
    # -------------------------------------------------------------
    now = timezone.now()
    camp_resp = client_mgr.post('/api/v1/campaigns/', {
        'title': 'Statewide Pulse Polio Drive 2026',
        'description': 'Outreach campaign for child immunization awareness',
        'campaign_type': 'AWARENESS',
        'objectives': 'Reach 50,000 households and achieve zero missed children',
        'starts_at': (now + timedelta(days=2)).isoformat(),
        'ends_at': (now + timedelta(days=32)).isoformat(),
        'segment_ids': [segment_id],
    }, format='json')
    assert camp_resp.status_code == status.HTTP_201_CREATED
    campaign_id = camp_resp.data['id']
    assert camp_resp.data['status'] == 'DRAFT'

    # Assign communication specialist
    assign_resp = client_mgr.post(f'/api/v1/campaigns/{campaign_id}/assignments/', {
        'membership_id': str(mem_spec.id)
    }, format='json')
    assert assign_resp.status_code in [status.HTTP_200_OK, status.HTTP_201_CREATED]

    # -------------------------------------------------------------
    # STEP 7: Campaign Review Lifecycle (Submit -> Admin Approval)
    # -------------------------------------------------------------
    sub_resp = client_mgr.post(f'/api/v1/campaigns/{campaign_id}/submit/')
    assert sub_resp.status_code == status.HTTP_200_OK
    assert sub_resp.data['status'] == 'IN_REVIEW'

    # Org Admin reviews & approves
    client_admin = auth_client_for('admin@mh-health.gov', org_health.id)
    appr_resp = client_admin.post(f'/api/v1/campaigns/{campaign_id}/approve/')
    assert appr_resp.status_code == status.HTTP_200_OK
    assert appr_resp.data['status'] == 'APPROVED'
    assert appr_resp.data['approved_by_name'] == 'Dr. Sunita Rao'

    # -------------------------------------------------------------
    # STEP 8: Communication Templates with Placeholders & Preview
    # -------------------------------------------------------------
    client_spec = auth_client_for('spec@mh-health.gov', org_health.id)

    tpl_resp = client_spec.post('/api/v1/templates/', {
        'name': 'Polio Health Reminder Hindi',
        'category': 'AWARENESS',
        'channel_types': ['EMAIL', 'SMS', 'WHATSAPP'],
        'language': 'Hindi',
        'subject': 'Public Notice: {{ campaign_title }}',
        'body_template': 'Dear {{ recipient_name }}, {{ organization_name }} reminds you of the camp in {{ city }} on {{ date }}.',
    }, format='json')
    assert tpl_resp.status_code == status.HTTP_201_CREATED
    template_id = tpl_resp.data['id']
    assert 'recipient_name' in tpl_resp.data['placeholders']
    assert 'organization_name' in tpl_resp.data['placeholders']

    # Template live preview
    prev_resp = client_spec.post(f'/api/v1/templates/{template_id}/preview/', {
        'sample_context': {'city': 'Pune', 'recipient_name': 'Kavita Joshi'}
    }, format='json')
    assert prev_resp.status_code == status.HTTP_200_OK
    assert 'Kavita Joshi' in prev_resp.data['rendered_body']
    assert 'Maharashtra Health Mission' in prev_resp.data['rendered_body']

    # -------------------------------------------------------------
    # STEP 9 & 10: Select Template & Independent Content Copying
    # -------------------------------------------------------------
    sel_resp = client_spec.post(f'/api/v1/campaigns/{campaign_id}/select-template/', {
        'template_id': template_id
    }, format='json')
    assert sel_resp.status_code == status.HTTP_201_CREATED

    copied_content = sel_resp.data['content']
    content_id = copied_content['id']
    initial_content_body = copied_content['content']
    assert "Dear {{ recipient_name }}" in initial_content_body

    # Verify CampaignContent has no template_id FK
    db_content = CampaignContent.objects.get(id=content_id)
    assert not hasattr(db_content, 'template_id')
    assert not hasattr(db_content, 'template')

    # Mutate the source reusable template in the library
    tpl_obj = CommunicationTemplate.objects.get(id=template_id)
    tpl_obj.body_template = "COMPLETELY ALTERED SOURCE TEMPLATE IN REUSABLE LIBRARY"
    tpl_obj.subject = "ALTERED SUBJECT"
    tpl_obj.save()

    # Verify campaign-specific content copy remains 100% UNCHANGED
    db_content.refresh_from_db()
    assert db_content.content == initial_content_body
    assert "COMPLETELY ALTERED" not in db_content.content
    assert "ALTERED SUBJECT" not in db_content.subject

    # Specialist can edit campaign content independently
    edit_resp = client_spec.patch(f'/api/v1/campaigns/{campaign_id}/contents/{content_id}/', {
        'content': initial_content_body + ' Bring immunization card.'
    }, format='json')
    assert edit_resp.status_code == status.HTTP_200_OK
    db_content.refresh_from_db()
    assert 'Bring immunization card.' in db_content.content

    # -------------------------------------------------------------
    # STEP 11: Security Gate — Recipient Denied Staff Endpoints
    # -------------------------------------------------------------
    client_rcp = APIClient()
    client_rcp.credentials(HTTP_AUTHORIZATION=f'Bearer {recipient_token}')

    res_aud_rcp = client_rcp.get('/api/v1/audience/')
    assert res_aud_rcp.status_code == status.HTTP_403_FORBIDDEN

    res_camp_rcp = client_rcp.get('/api/v1/campaigns/')
    assert res_camp_rcp.status_code == status.HTTP_403_FORBIDDEN

    res_tpl_rcp = client_rcp.get('/api/v1/templates/')
    assert res_tpl_rcp.status_code == status.HTTP_403_FORBIDDEN

    # -------------------------------------------------------------
    # STEP 12: Tenant Isolation — Org B cannot view Org A resources
    # -------------------------------------------------------------
    client_edu = auth_client_for('admin@ka-edu.gov', org_edu.id)

    # Cannot view Org Health's audience records
    aud_leak = client_edu.get(f"/api/v1/audience/{aud1_resp.data['id']}/")
    assert aud_leak.status_code == status.HTTP_404_NOT_FOUND

    # Cannot view Org Health's campaigns
    camp_leak = client_edu.get(f"/api/v1/campaigns/{campaign_id}/")
    assert camp_leak.status_code == status.HTTP_404_NOT_FOUND

    # Cannot view Org Health's templates
    tpl_leak = client_edu.get(f"/api/v1/templates/{template_id}/")
    assert tpl_leak.status_code == status.HTTP_404_NOT_FOUND
