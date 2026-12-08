from datetime import timedelta
from unittest.mock import patch
import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.audience.models import AudienceRecord
from apps.authentication.models import Recipient, StaffUser
from apps.campaigns.models import (
    Campaign,
    CampaignContent,
    CampaignStatus,
    CampaignType,
    ContentApprovalStatus,
)
from apps.channels.models import (
    Channel,
    ChannelStatus,
    ChannelSubscription,
    ChannelType,
    ChannelVisibility,
    DeliveryMediumCode,
    SubscriptionStatus,
)
from apps.distributions.adapters import get_channel_adapter
from apps.distributions.models import (
    DeliveryAttempt,
    DeliveryRecord,
    DeliveryStatus,
    DistributionJob,
    DistributionJobStatus,
    ErrorClassification,
)
from apps.distributions.tasks import deliver_single_record, execute_distribution_job
from apps.organizations.models import Organization, OrganizationMembership, StaffRole


@pytest.fixture
def dist_env(db):
    org_a = Organization.objects.create(name="Health Dept Dist", slug="health-dist")
    org_b = Organization.objects.create(name="Edu Dept Dist", slug="edu-dist")

    admin_a = StaffUser.objects.create_user(email="admin_d@example.org", password="password123", full_name="Admin D")
    mgr_a = StaffUser.objects.create_user(email="mgr_d@example.org", password="password123", full_name="Mgr D")
    spec_a = StaffUser.objects.create_user(email="spec_d@example.org", password="password123", full_name="Spec D")
    admin_b = StaffUser.objects.create_user(email="admin_b@example.org", password="password123", full_name="Admin B")

    mem_admin_a = OrganizationMembership.objects.create(organization=org_a, staff_user=admin_a, role=StaffRole.ORG_ADMIN)
    OrganizationMembership.objects.create(organization=org_a, staff_user=mgr_a, role=StaffRole.CAMPAIGN_MANAGER)
    OrganizationMembership.objects.create(organization=org_a, staff_user=spec_a, role=StaffRole.COMMUNICATION_SPECIALIST)
    OrganizationMembership.objects.create(organization=org_b, staff_user=admin_b, role=StaffRole.ORG_ADMIN)

    rcp_ur = Recipient.objects.create(email="urdu_rcp@example.org", full_name="Tariq Ali", phone="+919800000001", preferred_language="ur")
    rcp_ur.set_password("password123")
    rcp_ur.save()

    rcp_ta = Recipient.objects.create(email="tamil_rcp@example.org", full_name="Ananya S", phone="+919800000002", preferred_language="ta")
    rcp_ta.set_password("password123")
    rcp_ta.save()

    aud_ur = AudienceRecord.objects.create(
        organization=org_a,
        recipient=rcp_ur,
        full_name="Tariq Ali",
        email="urdu_rcp@example.org",
        phone="+919800000001",
        preferred_language="ur",
        city="Hyderabad",
        state="Telangana",
    )
    aud_ta = AudienceRecord.objects.create(
        organization=org_a,
        recipient=rcp_ta,
        full_name="Ananya S",
        email="tamil_rcp@example.org",
        phone="+919800000002",
        preferred_language="ta",
        city="Chennai",
        state="Tamil Nadu",
    )
    aud_org_b = AudienceRecord.objects.create(
        organization=org_b,
        full_name="Org B Citizen",
        email="orgb@example.org",
        phone="+919800000099",
        preferred_language="en",
    )

    camp_approved = Campaign.objects.create(
        organization=org_a,
        title="Polio Drive 2026",
        campaign_type=CampaignType.AWARENESS,
        status=CampaignStatus.APPROVED,
        created_by_membership=mem_admin_a,
    )
    camp_draft = Campaign.objects.create(
        organization=org_a,
        title="Draft Drive",
        campaign_type=CampaignType.AWARENESS,
        status=CampaignStatus.DRAFT,
        created_by_membership=mem_admin_a,
    )

    en_content = CampaignContent.objects.create(
        campaign=camp_approved,
        language="en",
        subject="Update from {{ organization_name }}",
        content="Hello {{ recipient_name }} in {{ city }}.",
        content_status="GENERATED",
        approval_status=ContentApprovalStatus.APPROVED,
    )
    ur_content = CampaignContent.objects.create(
        campaign=camp_approved,
        language="ur",
        subject="{{ organization_name }} اپ ڈیٹ",
        content="محترم {{ recipient_name }}، {{ city }} میں مہم جاری ہے۔",
        content_status="TRANSLATED",
        approval_status=ContentApprovalStatus.APPROVED,
    )

    return {
        "org_a": org_a,
        "org_b": org_b,
        "admin_a": admin_a,
        "mgr_a": mgr_a,
        "spec_a": spec_a,
        "admin_b": admin_b,
        "rcp_ur": rcp_ur,
        "rcp_ta": rcp_ta,
        "aud_ur": aud_ur,
        "aud_ta": aud_ta,
        "aud_org_b": aud_org_b,
        "camp_approved": camp_approved,
        "camp_draft": camp_draft,
        "en_content": en_content,
        "ur_content": ur_content,
    }


def _auth(client, email, org_id=None):
    res = client.post("/api/v1/auth/token/", {"email": email, "password": "password123"})
    assert res.status_code == 200
    h = {"HTTP_AUTHORIZATION": f"Bearer {res.data['access']}"}
    if org_id:
        h["HTTP_X_ORGANIZATION_ID"] = str(org_id)
    return h


def test_five_simulated_adapters_contract():
    for code, addr in [
        ("EMAIL", "user@example.org"),
        ("SMS", "+919876543210"),
        ("WHATSAPP", "+919876543210"),
        ("PUSH", "device-token-1"),
        ("WEB_BROADCAST", "rcp-uuid-1"),
    ]:
        adapter = get_channel_adapter(code)
        ok = adapter.deliver(subject="Alert", body="Health camp tomorrow.", target_address=addr)
        assert ok.success is True
        assert ok.terminal_status == "DELIVERED"
        assert ok.provider_reference.startswith(f"sim-{code.lower()}-")

        perm = adapter.deliver(subject="Alert", body="Test", target_address=addr, simulation_mode="SIMULATE_PERMANENT")
        assert perm.success is False
        assert perm.retry_eligible is False
        assert perm.error_classification == "PERMANENT"

        trans = adapter.deliver(subject="Alert", body="Test", target_address=addr, simulation_mode="SIMULATE_TRANSIENT")
        assert trans.success is False
        assert trans.retry_eligible is True
        assert trans.error_classification == "TRANSIENT"

    # Validation check: SMS without phone fails permanently
    sms_err = get_channel_adapter("SMS").deliver(subject="", body="Hi", target_address="")
    assert sms_err.success is False
    assert sms_err.retry_eligible is False


def test_delivery_record_target_integrity_and_cross_org_validation(dist_env):
    email_ch = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.EMAIL)
    job = DistributionJob.objects.create(organization=dist_env["org_a"], campaign=dist_env["camp_approved"])

    # Missing both audience_record and recipient
    with pytest.raises(ValidationError):
        DeliveryRecord.objects.create(
            organization=dist_env["org_a"],
            campaign=dist_env["camp_approved"],
            distribution_job=job,
            channel=email_ch,
            campaign_content=dist_env["en_content"],
        )

    # Mismatched audience_record.recipient and recipient
    with pytest.raises(ValidationError):
        DeliveryRecord.objects.create(
            organization=dist_env["org_a"],
            campaign=dist_env["camp_approved"],
            distribution_job=job,
            channel=email_ch,
            campaign_content=dist_env["en_content"],
            audience_record=dist_env["aud_ur"],
            recipient=dist_env["rcp_ta"],
        )

    # Cross-org audience_record
    with pytest.raises(ValidationError):
        DeliveryRecord.objects.create(
            organization=dist_env["org_a"],
            campaign=dist_env["camp_approved"],
            distribution_job=job,
            channel=email_ch,
            campaign_content=dist_env["en_content"],
            audience_record=dist_env["aud_org_b"],
        )


def test_distribution_rbac_approval_gate_and_tenant_isolation(client, dist_env):
    email_ch = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.EMAIL)
    admin_h = _auth(client, dist_env["admin_a"].email, dist_env["org_a"].id)
    spec_h = _auth(client, dist_env["spec_a"].email, dist_env["org_a"].id)
    org_b_h = _auth(client, dist_env["admin_b"].email, dist_env["org_b"].id)

    # Specialist cannot distribute (403)
    res_spec = client.post(
        f"/api/v1/campaigns/{dist_env['camp_approved'].id}/distributions/",
        {"channel_ids": [str(email_ch.id)]},
        content_type="application/json",
        **spec_h,
    )
    assert res_spec.status_code == 403

    # Draft campaign cannot be distributed (400)
    res_draft = client.post(
        f"/api/v1/campaigns/{dist_env['camp_draft'].id}/distributions/",
        {"channel_ids": [str(email_ch.id)]},
        content_type="application/json",
        **admin_h,
    )
    assert res_draft.status_code == 400

    # Admin creates scheduled distribution job
    future_dt = (timezone.now() + timedelta(hours=2)).isoformat()
    with patch("apps.distributions.tasks.execute_distribution_job.apply_async") as mock_eta:
        mock_eta.return_value.id = "celery-eta-1"
        res_sched = client.post(
            f"/api/v1/campaigns/{dist_env['camp_approved'].id}/distributions/",
            {"channel_ids": [str(email_ch.id)], "scheduled_at": future_dt},
            content_type="application/json",
            **admin_h,
        )
    assert res_sched.status_code == 201
    assert res_sched.data["status"] == DistributionJobStatus.SCHEDULED
    job_id = res_sched.data["id"]

    # Org B cannot access Org A's distribution job
    assert client.get(f"/api/v1/distributions/{job_id}/", **org_b_h).status_code == 404

    # Reschedule & Cancel
    new_dt = (timezone.now() + timedelta(hours=5)).isoformat()
    with patch("apps.distributions.tasks.execute_distribution_job.apply_async") as mock_eta2:
        mock_eta2.return_value.id = "celery-eta-2"
        res_resched = client.post(
            f"/api/v1/distributions/{job_id}/reschedule/",
            {"scheduled_at": new_dt},
            content_type="application/json",
            **admin_h,
        )
    assert res_resched.status_code == 200

    res_cancel = client.post(f"/api/v1/distributions/{job_id}/cancel/", {}, **admin_h)
    assert res_cancel.status_code == 200
    assert res_cancel.data["status"] == DistributionJobStatus.CANCELLED


def test_end_to_end_fanout_language_fallback_and_web_broadcast_portal(client, dist_env):
    email_ch = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.EMAIL)
    web_ch = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.WEB_BROADCAST)
    admin_h = _auth(client, dist_env["admin_a"].email, dist_env["org_a"].id)

    with patch("apps.distributions.tasks.execute_distribution_job.delay") as mock_delay:
        mock_delay.return_value.id = "celery-job-1"
        res = client.post(
            f"/api/v1/campaigns/{dist_env['camp_approved'].id}/distributions/",
            {"channel_ids": [str(email_ch.id), str(web_ch.id)]},
            content_type="application/json",
            **admin_h,
        )
    assert res.status_code == 201
    job_id = res.data["id"]

    # Execute fan-out synchronously with eager deliver_single_record
    with patch("apps.distributions.tasks.deliver_single_record.delay", side_effect=lambda rid: deliver_single_record(rid)):
        execute_distribution_job(job_id)

    job = DistributionJob.objects.get(id=job_id)
    assert job.status == DistributionJobStatus.COMPLETED
    assert job.total_targets == 4  # 2 audience records x 2 channels
    assert job.delivered_count == 4

    # Urdu recipient got Urdu variant; Tamil recipient fell back to English honestly
    ur_rec = DeliveryRecord.objects.filter(distribution_job=job, recipient=dist_env["rcp_ur"], channel=web_ch).first()
    ta_rec = DeliveryRecord.objects.filter(distribution_job=job, recipient=dist_env["rcp_ta"], channel=email_ch).first()
    assert ur_rec.delivered_language == "ur"
    assert "Tariq Ali" in ur_rec.rendered_body
    assert "{{" not in ur_rec.rendered_body
    assert ta_rec.delivered_language == "en"
    assert "Ananya S" in ta_rec.rendered_body

    # Duplicate execution of deliver_single_record does NOT create duplicate attempt
    deliver_single_record(str(ur_rec.id))
    assert ur_rec.attempts.count() == 1

    # Web Broadcast delivery is visible in existing Recipient Portal & markable as READ
    rcp_h = _auth(client, dist_env["rcp_ur"].email)
    inbox = client.get("/api/v1/portal/communications/", **rcp_h)
    assert inbox.status_code == 200
    assert inbox.data["count"] >= 1
    wb_item = next(i for i in inbox.data["results"] if i["id"] == str(ur_rec.id))
    assert wb_item["channel_medium"] == "WEB_BROADCAST"

    mark_res = client.post(f"/api/v1/portal/communications/{ur_rec.id}/read/", {}, **rcp_h)
    assert mark_res.status_code == 200
    ur_rec.refresh_from_db()
    assert ur_rec.status == DeliveryStatus.READ
    assert ur_rec.read_at is not None


def test_transient_retry_limit_and_permanent_failure(dist_env):
    sms_ch = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.SMS)
    email_ch = Channel.objects.get(channel_type=ChannelType.DELIVERY_MEDIUM, medium_code=DeliveryMediumCode.EMAIL)

    # 1. Transient failure -> retries up to max_attempts=3 with bounded backoff, then FAILED
    job_t = DistributionJob.objects.create(
        organization=dist_env["org_a"],
        campaign=dist_env["camp_approved"],
        simulation_mode="SIMULATE_TRANSIENT",
    )
    rec_t = DeliveryRecord.objects.create(
        organization=dist_env["org_a"],
        campaign=dist_env["camp_approved"],
        distribution_job=job_t,
        channel=sms_ch,
        campaign_content=dist_env["en_content"],
        audience_record=dist_env["aud_ur"],
        recipient=dist_env["rcp_ur"],
        rendered_subject="Subj",
        rendered_body="Body",
    )

    for expected_attempt in (1, 2):
        with pytest.raises(Exception):
            deliver_single_record.apply(args=[str(rec_t.id)], throw=True)
        rec_t.refresh_from_db()
        assert rec_t.attempt_count == expected_attempt
        assert rec_t.status == DeliveryStatus.QUEUED

    # 3rd attempt reaches max_attempts=3 -> terminal FAILED
    deliver_single_record.apply(args=[str(rec_t.id)], throw=True)
    rec_t.refresh_from_db()
    assert rec_t.attempt_count == 3
    assert rec_t.status == DeliveryStatus.FAILED
    attempts = list(rec_t.attempts.order_by("attempt_number"))
    assert len(attempts) == 3
    assert attempts[0].error_classification == ErrorClassification.TRANSIENT
    assert attempts[0].retry_eligible is True
    assert attempts[0].next_retry_at is not None
    assert attempts[2].retry_eligible is False

    # 2. Permanent failure -> BOUNCED immediately on attempt 1, no retry
    job_p = DistributionJob.objects.create(
        organization=dist_env["org_a"],
        campaign=dist_env["camp_approved"],
        simulation_mode="SIMULATE_PERMANENT",
    )
    rec_p = DeliveryRecord.objects.create(
        organization=dist_env["org_a"],
        campaign=dist_env["camp_approved"],
        distribution_job=job_p,
        channel=email_ch,
        campaign_content=dist_env["en_content"],
        audience_record=dist_env["aud_ta"],
        recipient=dist_env["rcp_ta"],
        rendered_subject="Subj",
        rendered_body="Body",
    )
    deliver_single_record(str(rec_p.id))
    rec_p.refresh_from_db()
    assert rec_p.attempt_count == 1
    assert rec_p.status == DeliveryStatus.BOUNCED
    assert rec_p.attempts.first().retry_eligible is False
