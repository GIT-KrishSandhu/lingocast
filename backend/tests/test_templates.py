import pytest
from rest_framework import status
from rest_framework.test import APIClient
from apps.organizations.models import Organization, StaffRole, OrganizationMembership
from apps.authentication.models import StaffUser, Recipient
from apps.campaigns.models import Campaign, CampaignStatus, CampaignType, CampaignTemplate, CampaignContent, CampaignAssignment
from apps.templates.models import CommunicationTemplate


@pytest.fixture
def api_client():
    return APIClient()


def get_auth_client(api_client, email, org_id=None, is_recipient=False):
    login_resp = api_client.post('/api/v1/auth/token/', {'email': email, 'password': 'Password123!'}, format='json')
    token = login_resp.json()['access']
    headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'}
    if org_id:
        headers['HTTP_X_ORGANIZATION_ID'] = str(org_id)
    api_client.credentials(**headers)
    return api_client


@pytest.fixture
def setup_template_env(db):
    org_a = Organization.objects.create(name="State Health Dept", slug="state-health-dept")
    org_b = Organization.objects.create(name="State Education Dept", slug="state-edu-dept")

    admin = StaffUser.objects.create_user(email="admin@health.org", password="Password123!", full_name="Admin Health")
    manager = StaffUser.objects.create_user(email="manager@health.org", password="Password123!", full_name="Manager Health")
    specialist_assigned = StaffUser.objects.create_user(email="spec1@health.org", password="Password123!", full_name="Spec Assigned")
    specialist_unassigned = StaffUser.objects.create_user(email="spec2@health.org", password="Password123!", full_name="Spec Unassigned")

    mem_admin = OrganizationMembership.objects.create(organization=org_a, staff_user=admin, role=StaffRole.ORG_ADMIN)
    mem_mgr = OrganizationMembership.objects.create(organization=org_a, staff_user=manager, role=StaffRole.CAMPAIGN_MANAGER)
    mem_spec1 = OrganizationMembership.objects.create(organization=org_a, staff_user=specialist_assigned, role=StaffRole.COMMUNICATION_SPECIALIST)
    mem_spec2 = OrganizationMembership.objects.create(organization=org_a, staff_user=specialist_unassigned, role=StaffRole.COMMUNICATION_SPECIALIST)

    user_b = StaffUser.objects.create_user(email="admin@edu.org", password="Password123!", full_name="Admin Edu")
    mem_b = OrganizationMembership.objects.create(organization=org_b, staff_user=user_b, role=StaffRole.ORG_ADMIN)

    recipient = Recipient.objects.create(email="citizen@citizen.org", full_name="Citizen One")
    recipient.set_password("Password123!")
    recipient.save()

    campaign = Campaign.objects.create(
        organization=org_a,
        title="Polio Outreach 2026",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=mem_mgr,
        status=CampaignStatus.DRAFT
    )
    CampaignAssignment.objects.create(campaign=campaign, membership=mem_spec1)

    template_a = CommunicationTemplate.objects.create(
        organization=org_a,
        name="Polio Advisory Alert",
        category=CampaignType.AWARENESS,
        language="Hindi",
        subject="Important Health Notice for {{ recipient_name }}",
        body_template="Dear {{ recipient_name }}, {{ organization_name }} invites you to the vaccination drive in {{ city }}.",
        created_by=manager
    )

    return {
        'org_a': org_a,
        'org_b': org_b,
        'admin': admin,
        'manager': manager,
        'spec1': specialist_assigned,
        'spec2': specialist_unassigned,
        'mem_admin': mem_admin,
        'mem_mgr': mem_mgr,
        'mem_spec1': mem_spec1,
        'mem_spec2': mem_spec2,
        'user_b': user_b,
        'mem_b': mem_b,
        'recipient': recipient,
        'campaign': campaign,
        'template_a': template_a,
    }


@pytest.mark.django_db
def test_template_crud_and_placeholder_extraction(api_client, setup_template_env):
    data = setup_template_env
    client = get_auth_client(api_client, data['manager'].email, data['org_a'].id)

    # 1. Create Template
    create_resp = client.post('/api/v1/templates/', {
        'name': 'Dengue Advisory SMS',
        'description': 'Rapid alert for monsoons',
        'category': 'EMERGENCY',
        'channel_types': ['SMS', 'WHATSAPP'],
        'language': 'English',
        'subject': 'Alert from {{ organization_name }}',
        'body_template': 'Hello {{ recipient_name }}, stay alert against dengue in {{ city }}. Date: {{ date }}.'
    }, format='json')

    assert create_resp.status_code == status.HTTP_201_CREATED
    template_id = create_resp.data['id']
    template = CommunicationTemplate.objects.get(id=template_id)
    assert template.name == 'Dengue Advisory SMS'
    assert 'recipient_name' in template.placeholders
    assert 'organization_name' in template.placeholders
    assert 'city' in template.placeholders
    assert 'date' in template.placeholders

    # 2. List Templates
    list_resp = client.get('/api/v1/templates/')
    assert list_resp.status_code == status.HTTP_200_OK
    assert list_resp.data['count'] >= 2

    # 3. Update Template
    patch_resp = client.patch(f'/api/v1/templates/{template_id}/', {
        'description': 'Updated description for alert'
    }, format='json')
    assert patch_resp.status_code == status.HTTP_200_OK
    template.refresh_from_db()
    assert template.description == 'Updated description for alert'

    # 4. Delete Template
    del_resp = client.delete(f'/api/v1/templates/{template_id}/')
    assert del_resp.status_code == status.HTTP_204_NO_CONTENT
    assert not CommunicationTemplate.objects.filter(id=template_id).exists()


@pytest.mark.django_db
def test_template_invalid_placeholders_rejected(api_client, setup_template_env):
    data = setup_template_env
    client = get_auth_client(api_client, data['manager'].email, data['org_a'].id)

    resp = client.post('/api/v1/templates/', {
        'name': 'Unsafe Template',
        'category': 'AWARENESS',
        'body_template': 'Hello {{ recipient_name }}, your secret code is {{ unauthorized_token }} or {{ eval(bad) }}.'
    }, format='json')

    assert resp.status_code == status.HTTP_400_BAD_REQUEST
    field_errors = resp.data.get('field_errors', resp.data)
    assert 'body_template' in field_errors
    assert 'Unsupported or malformed placeholders' in str(field_errors['body_template'])


@pytest.mark.django_db
def test_template_unique_name_per_organization(api_client, setup_template_env):
    data = setup_template_env
    client_a = get_auth_client(api_client, data['manager'].email, data['org_a'].id)

    # Attempt to create template with existing name in org_a
    resp_dupe = client_a.post('/api/v1/templates/', {
        'name': 'Polio Advisory Alert',
        'category': 'AWARENESS',
        'body_template': 'Duplicate name test.'
    }, format='json')
    assert resp_dupe.status_code == status.HTTP_400_BAD_REQUEST

    # Creating same name in org_b is allowed
    client_b = get_auth_client(APIClient(), data['user_b'].email, data['org_b'].id)
    resp_b = client_b.post('/api/v1/templates/', {
        'name': 'Polio Advisory Alert',
        'category': 'AWARENESS',
        'body_template': 'Same name allowed in separate org.'
    }, format='json')
    assert resp_b.status_code == status.HTTP_201_CREATED


@pytest.mark.django_db
def test_template_preview_endpoints(api_client, setup_template_env):
    data = setup_template_env
    client = get_auth_client(api_client, data['manager'].email, data['org_a'].id)
    template_id = data['template_a'].id

    # 1. Preview saved template
    prev_resp = client.post(f'/api/v1/templates/{template_id}/preview/', {
        'sample_context': {'recipient_name': 'Meera Sen', 'city': 'Nagpur'}
    }, format='json')
    assert prev_resp.status_code == status.HTTP_200_OK
    assert 'Meera Sen' in prev_resp.data['rendered_subject']
    assert 'State Health Dept' in prev_resp.data['rendered_body']
    assert 'Nagpur' in prev_resp.data['rendered_body']

    # 2. Raw preview endpoint
    raw_resp = client.post('/api/v1/templates/render-preview/', {
        'subject': 'Advisory for {{ recipient_name }}',
        'body_template': 'Greetings from {{ organization_name }} in {{ state }}.',
        'sample_context': {'state': 'Maharashtra'}
    }, format='json')
    assert raw_resp.status_code == status.HTTP_200_OK
    assert 'Aarav Sharma' in raw_resp.data['rendered_subject']
    assert 'Maharashtra' in raw_resp.data['rendered_body']


@pytest.mark.django_db
def test_campaign_select_template_copies_content_independently(api_client, setup_template_env):
    """
    CRITICAL CAMPAIGN CONTENT RULE:
    1. Selecting reusable template records CampaignTemplate.
    2. Copies template content into CampaignContent.
    3. CampaignContent has no template_id foreign key.
    4. Subsequent edits to the reusable template DO NOT alter the CampaignContent.
    """
    data = setup_template_env
    client = get_auth_client(api_client, data['manager'].email, data['org_a'].id)
    campaign_id = data['campaign'].id
    template = data['template_a']

    # 1. Select template into campaign
    select_resp = client.post(f'/api/v1/campaigns/{campaign_id}/select-template/', {
        'template_id': str(template.id)
    }, format='json')

    assert select_resp.status_code == status.HTTP_201_CREATED
    assert CampaignTemplate.objects.filter(campaign_id=campaign_id, template_id=template.id).exists()

    content_data = select_resp.data['content']
    content_id = content_data['id']
    content = CampaignContent.objects.get(id=content_id)
    assert content.subject == template.subject
    assert content.content == template.body_template
    assert content.language == template.language
    assert not hasattr(content, 'template_id')
    assert not hasattr(content, 'template')

    # 2. Edit original reusable template
    original_content_text = content.content
    template.body_template = "COMPLETELY CHANGED BODY: New advisory message."
    template.subject = "COMPLETELY CHANGED SUBJECT"
    template.save()

    # 3. Verify CampaignContent is totally unchanged!
    content.refresh_from_db()
    assert content.content == original_content_text
    assert "COMPLETELY CHANGED" not in content.content
    assert "COMPLETELY CHANGED" not in content.subject


@pytest.mark.django_db
def test_specialist_campaign_content_permissions(api_client, setup_template_env):
    data = setup_template_env
    campaign_id = data['campaign'].id

    # Spec 1 is assigned -> allowed to view/edit content
    client_spec1 = get_auth_client(api_client, data['spec1'].email, data['org_a'].id)
    res_list1 = client_spec1.get(f'/api/v1/campaigns/{campaign_id}/contents/')
    assert res_list1.status_code == status.HTTP_200_OK

    res_post1 = client_spec1.post(f'/api/v1/campaigns/{campaign_id}/contents/', {
        'language': 'Marathi',
        'subject': 'Marathi Subject',
        'content': 'Marathi body content for campaign.'
    }, format='json')
    assert res_post1.status_code == status.HTTP_201_CREATED

    # Spec 2 is NOT assigned -> 403 Forbidden or 404 Not Found (hidden from queryset)
    client_spec2 = get_auth_client(APIClient(), data['spec2'].email, data['org_a'].id)
    res_list2 = client_spec2.get(f'/api/v1/campaigns/{campaign_id}/contents/')
    assert res_list2.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]

    res_post2 = client_spec2.post(f'/api/v1/campaigns/{campaign_id}/contents/', {
        'language': 'English',
        'content': 'Unauthorized content'
    }, format='json')
    assert res_post2.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]


@pytest.mark.django_db
def test_recipient_forbidden_from_templates(api_client, setup_template_env):
    data = setup_template_env
    client_rcp = get_auth_client(api_client, data['recipient'].email)

    res = client_rcp.get('/api/v1/templates/')
    assert res.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_cross_tenant_template_isolation(api_client, setup_template_env):
    data = setup_template_env
    template_a_id = data['template_a'].id

    # User from Org B cannot read Org A's template
    client_b = get_auth_client(api_client, data['user_b'].email, data['org_b'].id)
    res_get = client_b.get(f'/api/v1/templates/{template_a_id}/')
    assert res_get.status_code == status.HTTP_404_NOT_FOUND

    # User from Org B cannot select Org A's template into an Org B campaign
    camp_b = Campaign.objects.create(
        organization=data['org_b'],
        title="Edu Drive",
        campaign_type=CampaignType.EDUCATIONAL,
        created_by_membership=data['mem_b'],
        status=CampaignStatus.DRAFT
    )
    res_sel = client_b.post(f'/api/v1/campaigns/{camp_b.id}/select-template/', {
        'template_id': str(template_a_id)
    }, format='json')
    assert res_sel.status_code == status.HTTP_404_NOT_FOUND
