import pytest
from rest_framework.test import APIClient
from apps.organizations.models import Organization, OrganizationMembership, StaffRole, MembershipStatus
from apps.authentication.models import StaffUser, Recipient

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def setup_tenants_and_users(db):
    org_health = Organization.objects.create(name='Health Dept', slug='health-dept')
    org_edu = Organization.objects.create(name='Edu Council', slug='edu-council')

    # Admin with memberships in both
    admin = StaffUser.objects.create_user(email='admin_test@example.org', password='Password123!', full_name='Admin Test')
    OrganizationMembership.objects.create(organization=org_health, staff_user=admin, role=StaffRole.ORG_ADMIN)
    OrganizationMembership.objects.create(organization=org_edu, staff_user=admin, role=StaffRole.ORG_ADMIN)

    # Manager in health only
    manager = StaffUser.objects.create_user(email='manager_test@example.org', password='Password123!', full_name='Manager Test')
    OrganizationMembership.objects.create(organization=org_health, staff_user=manager, role=StaffRole.CAMPAIGN_MANAGER)

    # Inactive Staff
    inactive_staff = StaffUser.objects.create_user(email='inactive_staff@example.org', password='Password123!', full_name='Inactive', is_active=False)
    OrganizationMembership.objects.create(organization=org_health, staff_user=inactive_staff, role=StaffRole.CAMPAIGN_MANAGER)

    # Recipient
    recipient = Recipient(email='recipient_test@example.org', full_name='Citizen Test', preferred_language='Hindi')
    recipient.set_password('Password123!')
    recipient.save()

    # Inactive Recipient
    inactive_recipient = Recipient(email='inactive_recipient@example.org', full_name='Inactive Citizen', is_active=False)
    inactive_recipient.set_password('Password123!')
    inactive_recipient.save()

    return {
        'org_health': org_health,
        'org_edu': org_edu,
        'admin': admin,
        'manager': manager,
        'inactive_staff': inactive_staff,
        'recipient': recipient,
        'inactive_recipient': inactive_recipient,
    }

@pytest.mark.django_db
def test_staff_login_success(api_client, setup_tenants_and_users):
    resp = api_client.post('/api/v1/auth/token/', {
        'email': 'admin_test@example.org',
        'password': 'Password123!'
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['actor_type'] == 'staff'
    assert 'access' in data
    assert 'refresh' in data
    assert data['user']['email'] == 'admin_test@example.org'
    assert len(data['memberships']) == 2

@pytest.mark.django_db
def test_recipient_login_success(api_client, setup_tenants_and_users):
    resp = api_client.post('/api/v1/auth/token/', {
        'email': 'recipient_test@example.org',
        'password': 'Password123!'
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['actor_type'] == 'recipient'
    assert 'access' in data
    assert 'refresh' in data
    assert data['user']['email'] == 'recipient_test@example.org'
    assert 'memberships' not in data

@pytest.mark.django_db
def test_login_invalid_credentials(api_client, setup_tenants_and_users):
    resp = api_client.post('/api/v1/auth/token/', {
        'email': 'admin_test@example.org',
        'password': 'WrongPassword!'
    }, format='json')
    assert resp.status_code == 401

@pytest.mark.django_db
def test_inactive_staff_login_blocked(api_client, setup_tenants_and_users):
    resp = api_client.post('/api/v1/auth/token/', {
        'email': 'inactive_staff@example.org',
        'password': 'Password123!'
    }, format='json')
    assert resp.status_code == 401
    assert 'inactive' in resp.json()['detail'].lower()

@pytest.mark.django_db
def test_inactive_recipient_login_blocked(api_client, setup_tenants_and_users):
    resp = api_client.post('/api/v1/auth/token/', {
        'email': 'inactive_recipient@example.org',
        'password': 'Password123!'
    }, format='json')
    assert resp.status_code == 401
    assert 'inactive' in resp.json()['detail'].lower()

@pytest.mark.django_db
def test_recipient_registration(api_client, setup_tenants_and_users):
    resp = api_client.post('/api/v1/auth/register/', {
        'email': 'new_citizen@example.org',
        'password': 'NewPassword123!',
        'full_name': 'New Citizen User',
        'preferred_language': 'Tamil'
    }, format='json')
    assert resp.status_code == 201
    data = resp.json()
    assert data['actor_type'] == 'recipient'
    assert data['user']['email'] == 'new_citizen@example.org'

    # Duplicate registration fails
    dup_resp = api_client.post('/api/v1/auth/register/', {
        'email': 'new_citizen@example.org',
        'password': 'NewPassword123!',
        'full_name': 'New Citizen User 2',
        'preferred_language': 'Tamil'
    }, format='json')
    assert dup_resp.status_code == 400

@pytest.mark.django_db
def test_me_endpoint_with_active_organization(api_client, setup_tenants_and_users):
    login_resp = api_client.post('/api/v1/auth/token/', {
        'email': 'admin_test@example.org',
        'password': 'Password123!'
    }, format='json')
    token = login_resp.json()['access']
    org_id = str(setup_tenants_and_users['org_health'].id)

    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}', HTTP_X_ORGANIZATION_ID=org_id)
    me_resp = api_client.get('/api/v1/me/')
    assert me_resp.status_code == 200
    me_data = me_resp.json()
    assert me_data['active_organization']['id'] == org_id
    assert 'org.admin' in me_data['permissions']

@pytest.mark.django_db
def test_organization_switching(api_client, setup_tenants_and_users):
    login_resp = api_client.post('/api/v1/auth/token/', {
        'email': 'admin_test@example.org',
        'password': 'Password123!'
    }, format='json')
    token = login_resp.json()['access']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    org_edu_id = str(setup_tenants_and_users['org_edu'].id)
    switch_resp = api_client.post('/api/v1/organizations/active/', {
        'organization_id': org_edu_id
    }, format='json')
    assert switch_resp.status_code == 200
    assert switch_resp.json()['active_organization']['id'] == org_edu_id

@pytest.mark.django_db
def test_manager_cannot_switch_to_unauthorized_organization(api_client, setup_tenants_and_users):
    login_resp = api_client.post('/api/v1/auth/token/', {
        'email': 'manager_test@example.org',
        'password': 'Password123!'
    }, format='json')
    token = login_resp.json()['access']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    # Try switching to edu council where manager has NO membership
    unauth_org_id = str(setup_tenants_and_users['org_edu'].id)
    switch_resp = api_client.post('/api/v1/organizations/active/', {
        'organization_id': unauth_org_id
    }, format='json')
    assert switch_resp.status_code == 403

@pytest.mark.django_db
def test_admin_staff_provisioning(api_client, setup_tenants_and_users):
    login_resp = api_client.post('/api/v1/auth/token/', {
        'email': 'admin_test@example.org',
        'password': 'Password123!'
    }, format='json')
    token = login_resp.json()['access']
    org_id = str(setup_tenants_and_users['org_health'].id)

    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}', HTTP_X_ORGANIZATION_ID=org_id)

    # Provision new staff
    prov_resp = api_client.post(f'/api/v1/organizations/{org_id}/staff/', {
        'email': 'new_staff@example.org',
        'full_name': 'New Provisioned Staff',
        'role': 'COMMUNICATION_SPECIALIST'
    }, format='json')
    assert prov_resp.status_code == 201
    prov_data = prov_resp.json()
    assert prov_data['email'] == 'new_staff@example.org'
    assert prov_data['role'] == 'COMMUNICATION_SPECIALIST'

    # List staff in organization
    list_resp = api_client.get(f'/api/v1/organizations/{org_id}/staff/')
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 3

@pytest.mark.django_db
def test_manager_cannot_provision_staff(api_client, setup_tenants_and_users):
    login_resp = api_client.post('/api/v1/auth/token/', {
        'email': 'manager_test@example.org',
        'password': 'Password123!'
    }, format='json')
    token = login_resp.json()['access']
    org_id = str(setup_tenants_and_users['org_health'].id)

    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}', HTTP_X_ORGANIZATION_ID=org_id)

    prov_resp = api_client.post(f'/api/v1/organizations/{org_id}/staff/', {
        'email': 'unauthorized_staff@example.org',
        'full_name': 'Unauthorized',
        'role': 'COMMUNICATION_SPECIALIST'
    }, format='json')
    assert prov_resp.status_code == 403

