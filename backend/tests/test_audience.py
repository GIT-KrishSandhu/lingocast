import pytest
from rest_framework.test import APIClient
from apps.organizations.models import Organization, OrganizationMembership, StaffRole
from apps.authentication.models import StaffUser, Recipient
from apps.audience.models import AudienceRecord

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def setup_audience_env(db):
    org_a = Organization.objects.create(name='Dept Health', slug='dept-health')
    org_b = Organization.objects.create(name='Dept Transport', slug='dept-transport')

    admin_a = StaffUser.objects.create_user(email='admin_a@health.org', password='Password123!', full_name='Admin Health')
    OrganizationMembership.objects.create(organization=org_a, staff_user=admin_a, role=StaffRole.ORG_ADMIN)

    manager_a = StaffUser.objects.create_user(email='manager_a@health.org', password='Password123!', full_name='Manager Health')
    OrganizationMembership.objects.create(organization=org_a, staff_user=manager_a, role=StaffRole.CAMPAIGN_MANAGER)

    specialist_a = StaffUser.objects.create_user(email='specialist_a@health.org', password='Password123!', full_name='Specialist Health')
    OrganizationMembership.objects.create(organization=org_a, staff_user=specialist_a, role=StaffRole.COMMUNICATION_SPECIALIST)

    # Global Recipient
    recipient = Recipient(email='citizen_match@example.org', full_name='Matched Citizen', preferred_language='Tamil')
    recipient.set_password('Password123!')
    recipient.save()

    return {
        'org_a': org_a,
        'org_b': org_b,
        'admin_a': admin_a,
        'manager_a': manager_a,
        'specialist_a': specialist_a,
        'recipient': recipient,
    }

def get_auth_client(api_client, email, org_id):
    login_resp = api_client.post('/api/v1/auth/token/', {'email': email, 'password': 'Password123!'}, format='json')
    token = login_resp.json()['access']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}', HTTP_X_ORGANIZATION_ID=str(org_id))
    return api_client

@pytest.mark.django_db
def test_audience_crud(api_client, setup_audience_env):
    client = get_auth_client(api_client, 'manager_a@health.org', setup_audience_env['org_a'].id)

    # Create
    create_resp = client.post('/api/v1/audience/', {
        'full_name': 'Ramesh Kumar',
        'email': 'ramesh@example.org',
        'phone': '+919876543210',
        'age': 35,
        'gender': 'Male',
        'occupation': 'Teacher',
        'preferred_language': 'Hindi',
        'state': 'Maharashtra',
        'district': 'Pune',
        'city': 'Pune',
    }, format='json')
    assert create_resp.status_code == 201
    created_id = create_resp.json()['id']

    # Read
    detail_resp = client.get(f'/api/v1/audience/{created_id}/')
    assert detail_resp.status_code == 200
    assert detail_resp.json()['full_name'] == 'Ramesh Kumar'

    # Update
    patch_resp = client.patch(f'/api/v1/audience/{created_id}/', {
        'occupation': 'Senior Lecturer'
    }, format='json')
    assert patch_resp.status_code == 200
    assert patch_resp.json()['occupation'] == 'Senior Lecturer'

    # Status Toggle
    status_resp = client.patch(f'/api/v1/audience/{created_id}/status/', {'is_active': False}, format='json')
    assert status_resp.status_code == 200
    assert status_resp.json()['is_active'] is False

@pytest.mark.django_db
def test_audience_duplicate_email_in_org_rejected(api_client, setup_audience_env):
    client = get_auth_client(api_client, 'manager_a@health.org', setup_audience_env['org_a'].id)

    client.post('/api/v1/audience/', {
        'full_name': 'First Contact',
        'email': 'duplicate@example.org',
        'preferred_language': 'Hindi'
    }, format='json')

    dup_resp = client.post('/api/v1/audience/', {
        'full_name': 'Second Contact',
        'email': 'DUPLICATE@EXAMPLE.ORG',
        'preferred_language': 'Hindi'
    }, format='json')
    assert dup_resp.status_code == 400

@pytest.mark.django_db
def test_audience_tenant_isolation(api_client, setup_audience_env):
    # Create record in Org A
    client_a = get_auth_client(api_client, 'admin_a@health.org', setup_audience_env['org_a'].id)
    create_resp = client_a.post('/api/v1/audience/', {
        'full_name': 'Health Audience',
        'email': 'health_patient@example.org',
        'preferred_language': 'English'
    }, format='json')
    rec_id = create_resp.json()['id']

    # Admin A creates an admin user in Org B
    admin_b = StaffUser.objects.create_user(email='admin_b@transport.org', password='Password123!', full_name='Admin B')
    OrganizationMembership.objects.create(organization=setup_audience_env['org_b'], staff_user=admin_b, role=StaffRole.ORG_ADMIN)

    client_b = APIClient()
    client_b = get_auth_client(client_b, 'admin_b@transport.org', setup_audience_env['org_b'].id)

    # Org B cannot see record from Org A
    detail_resp = client_b.get(f'/api/v1/audience/{rec_id}/')
    assert detail_resp.status_code == 404

    list_resp = client_b.get('/api/v1/audience/')
    assert list_resp.status_code == 200
    assert len(list_resp.json()['results']) == 0

@pytest.mark.django_db
def test_audience_csv_import(api_client, setup_audience_env):
    client = get_auth_client(api_client, 'admin_a@health.org', setup_audience_env['org_a'].id)

    csv_data = """full_name,email,phone,age,gender,occupation,preferred_language,state,district,city
Ananya Sen,ananya@example.org,+919999999991,28,Female,Engineer,Bengali,West Bengal,Kolkata,Kolkata
Citizen Match,citizen_match@example.org,+919999999992,30,Male,Lawyer,Tamil,Tamil Nadu,Chennai,Chennai
Duplicate Sen,ananya@example.org,+919999999993,29,Female,Doctor,Bengali,West Bengal,Kolkata,Kolkata
Invalid Email,invalid-email-address,+919999999994,40,Male,Banker,Hindi,Delhi,Central,Delhi
"""

    import_resp = client.post('/api/v1/audience/import/', {'csv_data': csv_data}, format='json')
    assert import_resp.status_code == 200
    data = import_resp.json()

    assert data['total_rows'] == 4
    assert data['created_count'] == 2
    assert data['duplicate_count'] == 1
    assert data['error_count'] == 2
    assert data['linked_count'] == 1 # citizen_match matched the global recipient

    # Check recipient link
    rec = AudienceRecord.objects.get(email='citizen_match@example.org')
    assert rec.recipient is not None
    assert rec.recipient.email == 'citizen_match@example.org'

