import pytest
from unittest.mock import patch
from apps.organizations.models import Organization, OrganizationMembership, StaffRole
from apps.authentication.models import StaffUser, Recipient
from apps.audience.models import AudienceRecord
from apps.templates.models import CommunicationTemplate
from apps.campaigns.models import (
    Campaign,
    CampaignContent,
    CampaignAssignment,
    CampaignDeliveryRecord,
    CampaignType,
    ContentApprovalStatus,
)


def _staff_headers(client, email, password="password123", org_id=None):
    res = client.post("/api/v1/auth/token/", {"email": email, "password": password})
    assert res.status_code == 200
    headers = {"HTTP_AUTHORIZATION": f"Bearer {res.data['access']}"}
    if org_id:
        headers["HTTP_X_ORGANIZATION_ID"] = str(org_id)
    return headers


def _recipient_headers(client, email, password="password123"):
    res = client.post("/api/v1/auth/token/", {"email": email, "password": password})
    assert res.status_code == 200
    return {"HTTP_AUTHORIZATION": f"Bearer {res.data['access']}"}


@pytest.fixture
def m2_repair_env(db):
    org_a = Organization.objects.create(name="Health Dept A")
    org_b = Organization.objects.create(name="Education Dept B")

    admin = StaffUser.objects.create_user(
        email="admin_a@example.org",
        password="password123",
        full_name="Admin A",
        preferred_language="en",
    )
    admin_mem = OrganizationMembership.objects.create(
        organization=org_a, staff_user=admin, role=StaffRole.ORG_ADMIN
    )

    spec_assigned = StaffUser.objects.create_user(
        email="spec_a@example.org", password="password123", full_name="Specialist Assigned"
    )
    spec_assigned_mem = OrganizationMembership.objects.create(
        organization=org_a,
        staff_user=spec_assigned,
        role=StaffRole.COMMUNICATION_SPECIALIST,
    )

    spec_unassigned = StaffUser.objects.create_user(
        email="spec_other@example.org", password="password123", full_name="Specialist Unassigned"
    )
    OrganizationMembership.objects.create(
        organization=org_a,
        staff_user=spec_unassigned,
        role=StaffRole.COMMUNICATION_SPECIALIST,
    )

    recipient_a = Recipient(
        email="citizen_a@example.org",
        full_name="Citizen Urdu",
        preferred_language="Urdu",
    )
    recipient_a.set_password("password123")
    recipient_a.save()

    aud_a = AudienceRecord.objects.create(
        organization=org_a,
        recipient=recipient_a,
        full_name="Citizen Urdu",
        email="citizen_a@example.org",
        preferred_language="ur",
        city="Lucknow",
        state="Uttar Pradesh",
    )

    recipient_b = Recipient(
        email="citizen_b@example.org",
        full_name="Citizen B",
        preferred_language="hi",
    )
    recipient_b.set_password("password123")
    recipient_b.save()
    AudienceRecord.objects.create(
        organization=org_b,
        recipient=recipient_b,
        full_name="Citizen B",
        email="citizen_b@example.org",
        preferred_language="hi",
    )

    campaign = Campaign.objects.create(
        organization=org_a,
        title="Monsoon Advisory 2026",
        campaign_type=CampaignType.AWARENESS,
        created_by_membership=admin_mem,
    )
    CampaignAssignment.objects.create(campaign=campaign, membership=spec_assigned_mem)

    return {
        "org_a": org_a,
        "org_b": org_b,
        "admin": admin,
        "spec_assigned": spec_assigned,
        "spec_unassigned": spec_unassigned,
        "recipient_a": recipient_a,
        "aud_a": aud_a,
        "recipient_b": recipient_b,
        "campaign": campaign,
    }


def test_staff_preferred_language_persistence_and_urdu_support(client, m2_repair_env):
    headers = _staff_headers(client, m2_repair_env["admin"].email, org_id=m2_repair_env["org_a"].id)

    res = client.patch(
        "/api/v1/me/",
        {"preferred_language": "Urdu"},
        content_type="application/json",
        **headers,
    )
    assert res.status_code == 200
    assert res.data["user"]["preferred_language"] == "ur"

    me_res = client.get("/api/v1/me/", **headers)
    assert me_res.status_code == 200
    assert me_res.data["user"]["preferred_language"] == "ur"

    bad_res = client.patch(
        "/api/v1/me/",
        {"preferred_language": "Klingon"},
        content_type="application/json",
        **headers,
    )
    assert bad_res.status_code == 400


def test_template_language_validation_and_consistent_preview(client, m2_repair_env):
    headers = _staff_headers(client, m2_repair_env["admin"].email, org_id=m2_repair_env["org_a"].id)

    tpl_res = client.post(
        "/api/v1/templates/",
        {
            "name": "Urdu Health Notice",
            "category": "AWARENESS",
            "channel_types": ["EMAIL"],
            "language": "Urdu",
            "subject": "Health Notice for {{ recipient_name }}",
            "body_template": "Preferred: {{ preferred_language }} in {{ city }}.",
        },
        content_type="application/json",
        **headers,
    )
    assert tpl_res.status_code == 201
    assert tpl_res.data["language"] == "Urdu"
    tpl_id = tpl_res.data["id"]

    prev_res = client.post(f"/api/v1/templates/{tpl_id}/preview/", {}, content_type="application/json", **headers)
    assert prev_res.status_code == 200
    assert prev_res.data["preview_language"] == "ur"
    assert prev_res.data["preview_language_name"] == "Urdu"
    assert "Preferred: Urdu in Mumbai." in prev_res.data["rendered_body"]

    with patch("apps.ai.services.AIServiceClient.translate_content") as mock_trans:
        mock_trans.side_effect = [
            {"translated_text": "स्वास्थ्य सूचना", "from_cache": False},
            {"translated_text": "मुंबई में सुरक्षित रहें", "from_cache": False},
        ]
        tr_res = client.post(
            f"/api/v1/templates/{tpl_id}/preview/",
            {"translate_to_language": "hi"},
            content_type="application/json",
            **headers,
        )
        assert tr_res.status_code == 200
        assert tr_res.data["is_translated_preview"] is True
        assert tr_res.data["rendered_body"] == "मुंबई में सुरक्षित रहें"


def test_send_demo_guards_and_portal_dynamic_preferred_language_inbox(client, m2_repair_env):
    org_a = m2_repair_env["org_a"]
    campaign = m2_repair_env["campaign"]
    admin_headers = _staff_headers(client, m2_repair_env["admin"].email, org_id=org_a.id)
    unassigned_headers = _staff_headers(client, m2_repair_env["spec_unassigned"].email, org_id=org_a.id)

    en_draft = CampaignContent.objects.create(
        campaign=campaign,
        language="English",
        subject="Monsoon Health Update",
        content="Boil drinking water during heavy rain.",
        content_status="GENERATED",
        approval_status=ContentApprovalStatus.DRAFT,
    )

    # 1. Unapproved content cannot be sent
    res_unapproved = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{en_draft.id}/send-demo/",
        {"audience_record_ids": [str(m2_repair_env["aud_a"].id)]},
        content_type="application/json",
        **admin_headers,
    )
    assert res_unapproved.status_code == 400

    # Approve English + create approved Hindi and Urdu variants
    en_draft.approval_status = ContentApprovalStatus.APPROVED
    en_draft.save(update_fields=["approval_status"])

    CampaignContent.objects.create(
        campaign=campaign,
        language="hi",
        subject="मानसून स्वास्थ्य अपडेट",
        content="भारी बारिश के दौरान पीने का पानी उबालें।",
        content_status="TRANSLATED",
        approval_status=ContentApprovalStatus.APPROVED,
    )
    CampaignContent.objects.create(
        campaign=campaign,
        language="ur",
        subject="مون سون صحت کی تازہ کاری",
        content="تیز بارش کے دوران پینے کا پانی ابال کر پیئیں۔",
        content_status="TRANSLATED",
        approval_status=ContentApprovalStatus.APPROVED,
    )

    # 2. Unassigned specialist cannot access unassigned campaign (filtered by get_queryset -> 404)
    res_unassigned = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{en_draft.id}/send-demo/",
        {"audience_record_ids": [str(m2_repair_env["aud_a"].id)]},
        content_type="application/json",
        **unassigned_headers,
    )
    assert res_unassigned.status_code in (403, 404)

    # 3. Cross-tenant recipient rejected
    res_cross = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{en_draft.id}/send-demo/",
        {"recipient_ids": [str(m2_repair_env["recipient_b"].id)]},
        content_type="application/json",
        **admin_headers,
    )
    assert res_cross.status_code == 400

    # 4. Admin sends approved alert to AudienceRecord in org_a
    res_send = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{en_draft.id}/send-demo/",
        {"audience_record_ids": [str(m2_repair_env["aud_a"].id)]},
        content_type="application/json",
        **admin_headers,
    )
    assert res_send.status_code == 201
    assert res_send.data["delivered_count"] == 1
    assert CampaignDeliveryRecord.objects.filter(campaign=campaign, recipient=m2_repair_env["recipient_a"]).count() == 1

    # 5. Recipient (preferred_language='Urdu' -> 'ur') opens portal inbox and gets Urdu variant dynamically
    rcp_headers = _recipient_headers(client, m2_repair_env["recipient_a"].email)
    inbox_ur = client.get("/api/v1/portal/communications/", **rcp_headers)
    assert inbox_ur.status_code == 200
    assert inbox_ur.data["count"] == 1
    item_ur = inbox_ur.data["results"][0]
    assert item_ur["language"] == "ur"
    assert item_ur["is_preferred_language_match"] is True
    assert "پینے کا پانی" in item_ur["body"]

    # 6. Recipient switches preference to Hindi -> inbox automatically shows Hindi variant
    client.patch(
        "/api/v1/me/",
        {"preferred_language": "hi"},
        content_type="application/json",
        **rcp_headers,
    )
    inbox_hi = client.get("/api/v1/portal/communications/", **rcp_headers)
    assert inbox_hi.status_code == 200
    item_hi = inbox_hi.data["results"][0]
    assert item_hi["language"] == "hi"
    assert item_hi["is_preferred_language_match"] is True
    assert "पानी उबालें" in item_hi["body"]

    # 7. Recipient switches to Tamil (no approved Tamil variant yet) -> honest fallback
    client.patch(
        "/api/v1/me/",
        {"preferred_language": "ta"},
        content_type="application/json",
        **rcp_headers,
    )
    inbox_ta = client.get("/api/v1/portal/communications/", **rcp_headers)
    assert inbox_ta.status_code == 200
    item_ta = inbox_ta.data["results"][0]
    assert item_ta["recipient_preferred_language"] == "ta"
    assert item_ta["is_preferred_language_match"] is False

    # 8. Mark as read persists
    mark_res = client.post(f"/api/v1/portal/communications/{item_ta['id']}/read/", {}, content_type="application/json", **rcp_headers)
    assert mark_res.status_code == 200
    assert mark_res.data["read_at"] is not None
    inbox_after = client.get("/api/v1/portal/communications/", **rcp_headers)
    assert inbox_after.data["unread_count"] == 0


def test_token_refresh_supports_both_staff_and_recipient_actors(client, m2_repair_env):
    # Recipient refresh must NOT crash with StaffUser.DoesNotExist (500)
    rcp_login = client.post(
        "/api/v1/auth/token/",
        {"email": m2_repair_env["recipient_a"].email, "password": "password123"},
    )
    assert rcp_login.status_code == 200
    rcp_refresh = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": rcp_login.data["refresh"]},
        content_type="application/json",
    )
    assert rcp_refresh.status_code == 200
    assert "access" in rcp_refresh.data and "refresh" in rcp_refresh.data

    # Staff refresh still works cleanly
    staff_login = client.post(
        "/api/v1/auth/token/",
        {"email": m2_repair_env["admin"].email, "password": "password123"},
    )
    assert staff_login.status_code == 200
    staff_refresh = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": staff_login.data["refresh"]},
        content_type="application/json",
    )
    assert staff_refresh.status_code == 200
    assert "access" in staff_refresh.data


def test_send_demo_and_portal_render_placeholders(client, m2_repair_env):
    org_a = m2_repair_env["org_a"]
    campaign = m2_repair_env["campaign"]
    admin_headers = _staff_headers(client, m2_repair_env["admin"].email, org_id=org_a.id)

    en_tpl_content = CampaignContent.objects.create(
        campaign=campaign,
        language="en",
        subject="Alert from {{ organization_name }}: {{ campaign_title }}",
        content=(
            "Dear {{ recipient_name }}, {{ organization_name }} is running "
            "{{ campaign_title }} in {{ city }}, {{ state }}. Language: {{ preferred_language }}."
        ),
        content_status="GENERATED",
        approval_status=ContentApprovalStatus.APPROVED,
    )
    CampaignContent.objects.create(
        campaign=campaign,
        language="ur",
        subject="{{ organization_name }} کی جانب سے اطلاع: {{ campaign_title }}",
        content="محترم {{ recipient_name }}، {{ city }}، {{ state }} میں {{ campaign_title }} جاری ہے۔ زبان: {{ preferred_language }}",
        content_status="TRANSLATED",
        approval_status=ContentApprovalStatus.APPROVED,
    )

    res_send = client.post(
        f"/api/v1/campaigns/{campaign.id}/contents/{en_tpl_content.id}/send-demo/",
        {"audience_record_ids": [str(m2_repair_env["aud_a"].id)]},
        content_type="application/json",
        **admin_headers,
    )
    assert res_send.status_code == 201
    delivery = res_send.data["deliveries"][0]
    assert "{{" not in delivery["delivered_subject"]
    assert "{{" not in delivery["delivered_body"]
    assert org_a.name in delivery["delivered_subject"]
    assert m2_repair_env["recipient_a"].full_name in delivery["delivered_body"]
    assert m2_repair_env["aud_a"].city in delivery["delivered_body"]
    assert m2_repair_env["aud_a"].state in delivery["delivered_body"]

    rcp_headers = _recipient_headers(client, m2_repair_env["recipient_a"].email)
    inbox = client.get("/api/v1/portal/communications/", **rcp_headers)
    assert inbox.status_code == 200
    item = inbox.data["results"][0]
    assert "{{" not in item["subject"]
    assert "{{" not in item["body"]
    assert m2_repair_env["recipient_a"].full_name in item["body"]
    assert m2_repair_env["aud_a"].city in item["body"]
    assert "Monsoon Advisory 2026" in item["body"]
    assert "Urdu" in item["body"]


