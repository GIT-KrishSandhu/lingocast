from datetime import timedelta
import pytest
from django.utils import timezone
from apps.authentication.models import StaffUser, Recipient
from apps.organizations.models import Organization, OrganizationMembership, StaffRole
from apps.channels.models import (
    Channel,
    ChannelSubscription,
    ChannelInvitation,
    ChannelType,
    ChannelVisibility,
    ChannelStatus,
    SubscriptionStatus,
    InvitationStatus,
)


@pytest.fixture
def channel_env(db):
    org_a = Organization.objects.create(name="Health Dept", slug="health-dept-ch")
    org_b = Organization.objects.create(name="Education Dept", slug="edu-dept-ch")

    admin_a = StaffUser.objects.create_user(email="admin_ch_a@example.org", password="password123", full_name="Admin A")
    spec_a = StaffUser.objects.create_user(email="spec_ch_a@example.org", password="password123", full_name="Spec A")
    admin_b = StaffUser.objects.create_user(email="admin_ch_b@example.org", password="password123", full_name="Admin B")

    OrganizationMembership.objects.create(organization=org_a, staff_user=admin_a, role=StaffRole.ORG_ADMIN)
    OrganizationMembership.objects.create(organization=org_a, staff_user=spec_a, role=StaffRole.COMMUNICATION_SPECIALIST)
    OrganizationMembership.objects.create(organization=org_b, staff_user=admin_b, role=StaffRole.ORG_ADMIN)

    rcp_1 = Recipient.objects.create(email="citizen1@example.org", full_name="Citizen One", preferred_language="en")
    rcp_1.set_password("password123")
    rcp_1.save()

    rcp_2 = Recipient.objects.create(email="citizen2@example.org", full_name="Citizen Two", preferred_language="hi")
    rcp_2.set_password("password123")
    rcp_2.save()

    return {
        "org_a": org_a,
        "org_b": org_b,
        "admin_a": admin_a,
        "spec_a": spec_a,
        "admin_b": admin_b,
        "rcp_1": rcp_1,
        "rcp_2": rcp_2,
    }


def _auth_headers(client, email, org_id=None):
    res = client.post("/api/v1/auth/token/", {"email": email, "password": "password123"})
    assert res.status_code == 200
    headers = {"HTTP_AUTHORIZATION": f"Bearer {res.data['access']}"}
    if org_id:
        headers["HTTP_X_ORGANIZATION_ID"] = str(org_id)
    return headers


def test_seeded_platform_delivery_mediums_and_directory(client, channel_env):
    headers = _auth_headers(client, channel_env["admin_a"].email, org_id=channel_env["org_a"].id)
    res = client.get("/api/v1/channels/", **headers)
    assert res.status_code == 200
    mediums = {c["medium_code"] for c in res.data if c["channel_type"] == "DELIVERY_MEDIUM"}
    assert mediums == {"EMAIL", "SMS", "WHATSAPP", "PUSH", "WEB_BROADCAST"}


def test_staff_publishing_channel_rbac_and_soft_deactivation(client, channel_env):
    admin_headers = _auth_headers(client, channel_env["admin_a"].email, org_id=channel_env["org_a"].id)
    spec_headers = _auth_headers(client, channel_env["spec_a"].email, org_id=channel_env["org_a"].id)
    org_b_headers = _auth_headers(client, channel_env["admin_b"].email, org_id=channel_env["org_b"].id)

    # Specialist cannot create publishing channels
    denied = client.post(
        "/api/v1/channels/publishing/",
        {"name": "Denied Channel", "visibility": "PUBLIC"},
        content_type="application/json",
        **spec_headers,
    )
    assert denied.status_code == 403

    # Admin creates public publishing channel
    created = client.post(
        "/api/v1/channels/publishing/",
        {"name": "Public Health Alerts", "description": "Statewide alerts", "visibility": "PUBLIC", "medium_code": "WEB_BROADCAST"},
        content_type="application/json",
        **admin_headers,
    )
    assert created.status_code == 201
    ch_id = created.data["id"]

    # Org B cannot access Org A's publishing channel
    cross = client.get(f"/api/v1/channels/publishing/{ch_id}/", **org_b_headers)
    assert cross.status_code == 404

    # Soft deactivation preserves DB row
    deact = client.delete(f"/api/v1/channels/publishing/{ch_id}/", **admin_headers)
    assert deact.status_code == 200
    assert Channel.objects.get(id=ch_id).status == ChannelStatus.INACTIVE


def test_recipient_discovery_subscription_and_private_invitation_flow(client, channel_env):
    admin_headers = _auth_headers(client, channel_env["admin_a"].email, org_id=channel_env["org_a"].id)
    rcp1_headers = _auth_headers(client, channel_env["rcp_1"].email)
    rcp2_headers = _auth_headers(client, channel_env["rcp_2"].email)

    pub_res = client.post(
        "/api/v1/channels/publishing/",
        {"name": "Community Broadcast", "visibility": "PUBLIC", "medium_code": "WEB_BROADCAST"},
        content_type="application/json",
        **admin_headers,
    )
    priv_res = client.post(
        "/api/v1/channels/publishing/",
        {"name": "District Officers Private", "visibility": "PRIVATE", "medium_code": "EMAIL"},
        content_type="application/json",
        **admin_headers,
    )
    pub_id = pub_res.data["id"]
    priv_id = priv_res.data["id"]

    # Uninvited recipient sees PUBLIC channel only (PRIVATE hidden)
    disc_1 = client.get("/api/v1/portal/channels/", **rcp1_headers)
    assert disc_1.status_code == 200
    visible_ids = {c["id"] for c in disc_1.data["results"]}
    assert pub_id in visible_ids
    assert priv_id not in visible_ids

    # Direct subscribe to PRIVATE channel rejected without accepted invitation
    priv_sub_denied = client.post(
        "/api/v1/portal/subscriptions/",
        {"channel_id": priv_id},
        content_type="application/json",
        **rcp1_headers,
    )
    assert priv_sub_denied.status_code == 403

    # Subscribe & unsubscribe to PUBLIC channel preserves history
    sub_res = client.post(
        "/api/v1/portal/subscriptions/",
        {"channel_id": pub_id},
        content_type="application/json",
        **rcp1_headers,
    )
    assert sub_res.status_code == 201
    assert sub_res.data["status"] == SubscriptionStatus.ACTIVE

    unsub_res = client.post(f"/api/v1/portal/subscriptions/{pub_id}/unsubscribe/", {}, **rcp1_headers)
    assert unsub_res.status_code == 200
    assert unsub_res.data["status"] == SubscriptionStatus.UNSUBSCRIBED
    assert ChannelSubscription.objects.filter(channel_id=pub_id, recipient=channel_env["rcp_1"]).count() == 1

    # Admin invites rcp_1 to PRIVATE channel
    inv_res = client.post(
        f"/api/v1/channels/publishing/{priv_id}/invitations/",
        {"invitee_email": channel_env["rcp_1"].email},
        content_type="application/json",
        **admin_headers,
    )
    assert inv_res.status_code == 201
    raw_token = inv_res.data["invitation_token"]
    inv_id = inv_res.data["id"]

    # rcp_2 cannot accept rcp_1's invitation
    wrong_accept = client.post(
        "/api/v1/portal/invitations/accept/",
        {"token": raw_token},
        content_type="application/json",
        **rcp2_headers,
    )
    assert wrong_accept.status_code == 403

    # rcp_1 sees invitation and accepts it -> activates subscription
    inv_list = client.get("/api/v1/portal/invitations/", **rcp1_headers)
    assert inv_list.data["count"] == 1
    assert inv_list.data["results"][0]["id"] == inv_id

    accept_res = client.post(
        "/api/v1/portal/invitations/accept/",
        {"token": raw_token},
        content_type="application/json",
        **rcp1_headers,
    )
    assert accept_res.status_code == 200
    assert accept_res.data["invitation"]["status"] == InvitationStatus.ACCEPTED
    assert accept_res.data["subscription"]["status"] == SubscriptionStatus.ACTIVE
