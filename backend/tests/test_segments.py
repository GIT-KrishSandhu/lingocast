import pytest
from rest_framework.test import APIClient
from apps.organizations.models import Organization, OrganizationMembership, StaffRole
from apps.authentication.models import StaffUser
from apps.audience.models import AudienceRecord
from apps.segments.models import AudienceSegment

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def setup_segment_env(db):
    org_health = Organization.objects.create(name='Health Dept', slug='health-dept')
    org_edu = Organization.objects.create(name='Edu Dept', slug='edu-dept')

    # Manager in Health
    manager = StaffUser.objects.create_user(email='manager_seg@health.org', password='Password123!', full_name='Manager Seg')
    OrganizationMembership.objects.create(organization=org_health, staff_user=manager, role=StaffRole.CAMPAIGN_MANAGER)

    # Manager in Edu
    manager_edu = StaffUser.objects.create_user(email='manager_seg@edu.org', password='Password123!', full_name='Manager Edu')
    OrganizationMembership.objects.create(organization=org_edu, staff_user=manager_edu, role=StaffRole.CAMPAIGN_MANAGER)

    # Populate sample audience in Health
    AudienceRecord.objects.create(
        organization=org_health,
        full_name='Amitabh Joshi',
        email='amitabh@health.org',
        age=30,
        preferred_language='Hindi',
        state='Maharashtra',
        city='Mumbai',
        gender='Male',
        is_active=True
    )
    AudienceRecord.objects.create(
        organization=org_health,
        full_name='Sneha Patil',
        email='sneha@health.org',
        age=22,
        preferred_language='Marathi',
        state='Maharashtra',
        city='Pune',
        gender='Female',
        is_active=True
    )
    AudienceRecord.objects.create(
        organization=org_health,
        full_name='John Thomas',
        email='john@health.org',
        age=45,
        preferred_language='Hindi',
        state='Delhi',
        city='New Delhi',
        gender='Male',
        is_active=True
    )

    # Populate audience in Edu (Tenant isolation check)
    AudienceRecord.objects.create(
        organization=org_edu,
        full_name='Edu Contact',
        email='edu@edu.org',
        age=30,
        preferred_language='Hindi',
        state='Maharashtra',
        city='Mumbai',
        is_active=True
    )

    return {
        'org_health': org_health,
        'org_edu': org_edu,
        'manager': manager,
        'manager_edu': manager_edu,
    }

def get_auth_client(api_client, email, org_id):
    login_resp = api_client.post('/api/v1/auth/token/', {'email': email, 'password': 'Password123!'}, format='json')
    token = login_resp.json()['access']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}', HTTP_X_ORGANIZATION_ID=str(org_id))
    return api_client

@pytest.mark.django_db
def test_segment_preview_and_count_and_logic(api_client, setup_segment_env):
    client = get_auth_client(api_client, 'manager_seg@health.org', setup_segment_env['org_health'].id)

    # 1. Hindi AND Age >= 25 (Amitabh=30, John=45 -> Expected: 2)
    preview_resp = client.post('/api/v1/segments/preview/', {
        'criteria': {
            'operator': 'AND',
            'conditions': [
                {'field': 'preferred_language', 'operator': 'iexact', 'value': 'Hindi'},
                {'field': 'age', 'operator': 'gte', 'value': 25}
            ]
        }
    }, format='json')

    assert preview_resp.status_code == 200
    data = preview_resp.json()
    assert data['matching_count'] == 2
    assert len(data['sample_records']) == 2
    emails = [r['email'] for r in data['sample_records']]
    assert 'amitabh@health.org' in emails
    assert 'john@health.org' in emails
    # Ensure Edu record is not included (tenant isolation)
    assert 'edu@edu.org' not in emails

@pytest.mark.django_db
def test_segment_preview_or_logic(api_client, setup_segment_env):
    client = get_auth_client(api_client, 'manager_seg@health.org', setup_segment_env['org_health'].id)

    # 2. Marathi OR State == Delhi (Sneha, John -> Expected: 2)
    preview_resp = client.post('/api/v1/segments/preview/', {
        'criteria': {
            'operator': 'OR',
            'conditions': [
                {'field': 'preferred_language', 'operator': 'iexact', 'value': 'Marathi'},
                {'field': 'state', 'operator': 'iexact', 'value': 'Delhi'}
            ]
        }
    }, format='json')

    assert preview_resp.status_code == 200
    assert preview_resp.json()['matching_count'] == 2

@pytest.mark.django_db
def test_segment_crud_and_computed_count(api_client, setup_segment_env):
    client = get_auth_client(api_client, 'manager_seg@health.org', setup_segment_env['org_health'].id)

    # Create saved segment
    create_resp = client.post('/api/v1/segments/', {
        'name': 'Maharashtra Youth',
        'description': 'Contacts residing in Maharashtra under age 35',
        'criteria': {
            'operator': 'AND',
            'conditions': [
                {'field': 'state', 'operator': 'iexact', 'value': 'Maharashtra'},
                {'field': 'age', 'operator': 'lte', 'value': 35}
            ]
        }
    }, format='json')

    assert create_resp.status_code == 201
    seg_data = create_resp.json()
    assert seg_data['name'] == 'Maharashtra Youth'
    # Amitabh (30) and Sneha (22) match -> count: 2
    assert seg_data['matching_count'] == 2

    seg_id = seg_data['id']

    # Read
    detail_resp = client.get(f'/api/v1/segments/{seg_id}/')
    assert detail_resp.status_code == 200
    assert detail_resp.json()['matching_count'] == 2

    # Update criteria to only Marathi
    update_resp = client.patch(f'/api/v1/segments/{seg_id}/', {
        'criteria': {
            'operator': 'AND',
            'conditions': [
                {'field': 'preferred_language', 'operator': 'iexact', 'value': 'Marathi'}
            ]
        }
    }, format='json')
    assert update_resp.status_code == 200
    # Sneha only -> count: 1
    assert update_resp.json()['matching_count'] == 1

@pytest.mark.django_db
def test_segment_invalid_field_and_operator_rejected(api_client, setup_segment_env):
    client = get_auth_client(api_client, 'manager_seg@health.org', setup_segment_env['org_health'].id)

    # Invalid field
    resp_field = client.post('/api/v1/segments/preview/', {
        'criteria': {
            'operator': 'AND',
            'conditions': [{'field': 'social_credit_score', 'operator': 'gte', 'value': 100}]
        }
    }, format='json')
    assert resp_field.status_code == 400

    # Invalid operator on age
    resp_op = client.post('/api/v1/segments/preview/', {
        'criteria': {
            'operator': 'AND',
            'conditions': [{'field': 'age', 'operator': 'icontains', 'value': 30}]
        }
    }, format='json')
    assert resp_op.status_code == 400

@pytest.mark.django_db
def test_segment_tenant_isolation(api_client, setup_segment_env):
    client_health = get_auth_client(api_client, 'manager_seg@health.org', setup_segment_env['org_health'].id)
    create_resp = client_health.post('/api/v1/segments/', {
        'name': 'Health Segment',
        'criteria': {'operator': 'AND', 'conditions': []}
    }, format='json')
    seg_id = create_resp.json()['id']

    client_edu = APIClient()
    client_edu = get_auth_client(client_edu, 'manager_seg@edu.org', setup_segment_env['org_edu'].id)

    # Edu manager cannot read Health segment
    get_resp = client_edu.get(f'/api/v1/segments/{seg_id}/')
    assert get_resp.status_code == 404

