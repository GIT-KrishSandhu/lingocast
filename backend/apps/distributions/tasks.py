from datetime import timedelta
import logging
from celery import shared_task
from django.db import IntegrityError, transaction
from django.utils import timezone
from apps.audience.models import AudienceRecord
from apps.campaigns.models import CampaignContent, CampaignStatus, ContentApprovalStatus
from apps.campaigns.utils import build_campaign_delivery_context, render_campaign_message
from apps.channels.models import ChannelSubscription, ChannelType, DeliveryMediumCode, SubscriptionStatus
from apps.core.languages import normalize_language_code
from apps.distributions.adapters import get_channel_adapter
from apps.distributions.models import (
    AttemptStatus,
    DeliveryAttempt,
    DeliveryRecord,
    DeliveryStatus,
    DistributionJob,
    DistributionJobStatus,
    ErrorClassification,
)
from apps.segments.evaluator import validate_and_build_q_object

logger = logging.getLogger("lingocast.apps.distributions.tasks")


def _resolve_target_address(channel, audience_record, recipient) -> str:
    medium = channel.medium_code or DeliveryMediumCode.WEB_BROADCAST
    email = (recipient.email if recipient else None) or (audience_record.email if audience_record else '') or ''
    phone = (recipient.phone if recipient else None) or (audience_record.phone if audience_record else '') or ''
    if medium == DeliveryMediumCode.EMAIL:
        return email
    if medium in (DeliveryMediumCode.SMS, DeliveryMediumCode.WHATSAPP):
        return phone or email
    return str(recipient.id if recipient else audience_record.id)


def _resolve_targets_for_job(job: DistributionJob, channel):
    """
    Resolve eligible (AudienceRecord, Recipient) tuples for a job + channel.
    - Publishing channels target active ChannelSubscribers (linked to org AudienceRecord if present).
    - Platform delivery mediums target campaign segment-matched active AudienceRecords (or all active org records).
    """
    campaign = job.campaign
    org = job.organization

    if channel.channel_type == ChannelType.PUBLISHING:
        subs = (
            ChannelSubscription.objects.filter(channel=channel, status=SubscriptionStatus.ACTIVE)
            .select_related('recipient')
        )
        targets = []
        for sub in subs:
            aud = AudienceRecord.objects.filter(
                organization=org,
                recipient=sub.recipient,
                is_active=True,
            ).first()
            targets.append((aud, sub.recipient))
        return targets

    segments = list(campaign.segments.all())
    base_qs = AudienceRecord.objects.filter(organization=org, is_active=True).select_related('recipient')
    if segments:
        combined_q = None
        for seg in segments:
            seg_q = validate_and_build_q_object(seg.criteria)
            combined_q = seg_q if combined_q is None else (combined_q | seg_q)
        if combined_q is not None:
            base_qs = base_qs.filter(combined_q).distinct()

    return [(aud, aud.recipient) for aud in base_qs]


@shared_task(bind=True, max_retries=3, default_retry_delay=5, soft_time_limit=150, time_limit=180)
def execute_distribution_job(self, job_id: str):
    """
    Fan-out a DistributionJob into DeliveryRecords per (target, channel) and enqueue per-record delivery.
    """
    try:
        job = (
            DistributionJob.objects.select_related('organization', 'campaign')
            .prefetch_related('channels', 'campaign__contents', 'campaign__segments')
            .get(id=job_id)
        )
    except DistributionJob.DoesNotExist:
        logger.error("DistributionJob %s does not exist.", job_id)
        return

    if job.status in (DistributionJobStatus.CANCELLED, DistributionJobStatus.COMPLETED):
        logger.info("DistributionJob %s is %s. Skipping.", job_id, job.status)
        return

    # Guard against premature execution if rescheduled to a later time
    if job.scheduled_at and job.scheduled_at > timezone.now() + timedelta(seconds=2):
        logger.info("DistributionJob %s scheduled for future (%s). Skipping early run.", job_id, job.scheduled_at)
        return

    approved_variants = list(
        job.campaign.contents.filter(approval_status=ContentApprovalStatus.APPROVED).order_by('-updated_at')
    )
    if not approved_variants:
        job.status = DistributionJobStatus.FAILED
        job.completed_at = timezone.now()
        job.execution_context = {**job.execution_context, 'error': 'No APPROVED CampaignContent available.'}
        job.save(update_fields=['status', 'completed_at', 'execution_context', 'updated_at'])
        return

    approved_by_lang = {}
    for var in approved_variants:
        norm = normalize_language_code(var.language)
        if norm and norm not in approved_by_lang:
            approved_by_lang[norm] = var
    fallback_content = approved_by_lang.get('en', approved_variants[0])

    with transaction.atomic():
        job.status = DistributionJobStatus.PROCESSING
        if not job.started_at:
            job.started_at = timezone.now()
        job.save(update_fields=['status', 'started_at', 'updated_at'])

        if job.campaign.status in (CampaignStatus.APPROVED, CampaignStatus.SCHEDULED):
            job.campaign.status = CampaignStatus.RUNNING
            job.campaign.save(update_fields=['status', 'updated_at'])

        created_record_ids = []
        existing_records = list(job.delivery_records.filter(status=DeliveryStatus.QUEUED).values_list('id', flat=True))
        if existing_records:
            created_record_ids = [str(rid) for rid in existing_records]
        else:
            for channel in job.channels.all():
                targets = _resolve_targets_for_job(job, channel)
                for aud, rcp in targets:
                    if not aud and not rcp:
                        continue
                    pref_lang = normalize_language_code(
                        (rcp.preferred_language if rcp else None)
                        or (aud.preferred_language if aud else None)
                    ) or 'en'
                    selected_content = approved_by_lang.get(pref_lang, fallback_content)
                    actual_lang = normalize_language_code(selected_content.language) or 'en'

                    ctx = build_campaign_delivery_context(
                        campaign=job.campaign,
                        organization=job.organization,
                        recipient=rcp,
                        audience_record=aud,
                        language_code=actual_lang,
                    )
                    subj, body = render_campaign_message(
                        subject=selected_content.subject,
                        body=selected_content.content,
                        context=ctx,
                        fallback_subject=job.campaign.title,
                    )
                    rec = DeliveryRecord.objects.create(
                        organization=job.organization,
                        campaign=job.campaign,
                        distribution_job=job,
                        channel=channel,
                        campaign_content=selected_content,
                        audience_record=aud,
                        recipient=rcp,
                        delivered_language=actual_lang,
                        rendered_subject=subj,
                        rendered_body=body,
                        status=DeliveryStatus.QUEUED,
                    )
                    created_record_ids.append(str(rec.id))

        job.refresh_counters()

    for rid in created_record_ids:
        deliver_single_record.delay(rid)


@shared_task(bind=True, max_retries=3, default_retry_delay=5, soft_time_limit=150, time_limit=180)
def deliver_single_record(self, delivery_record_id: str):
    """
    Execute a single DeliveryRecord via its channel adapter with bounded exponential retry
    for transient failures and idempotent DeliveryAttempt tracking.
    """
    try:
        record = DeliveryRecord.objects.select_related(
            'distribution_job', 'channel', 'audience_record', 'recipient'
        ).get(id=delivery_record_id)
    except DeliveryRecord.DoesNotExist:
        logger.error("DeliveryRecord %s does not exist.", delivery_record_id)
        return

    if record.distribution_job.status == DistributionJobStatus.CANCELLED:
        return

    if record.status in (DeliveryStatus.DELIVERED, DeliveryStatus.READ, DeliveryStatus.BOUNCED):
        return

    if record.attempt_count >= record.max_attempts:
        if record.status != DeliveryStatus.FAILED:
            record.status = DeliveryStatus.FAILED
            record.failed_at = record.failed_at or timezone.now()
            record.save(update_fields=['status', 'failed_at', 'updated_at'])
            record.distribution_job.refresh_counters()
        return

    attempt_num = record.attempt_count + 1

    # Idempotency guard: prevent duplicate DeliveryAttempt on duplicate Celery task execution
    try:
        with transaction.atomic():
            attempt, created = DeliveryAttempt.objects.get_or_create(
                delivery_record=record,
                attempt_number=attempt_num,
                defaults={'status': AttemptStatus.PROCESSING},
            )
            if not created and attempt.status != AttemptStatus.PROCESSING:
                return
    except IntegrityError:
        return

    target_address = _resolve_target_address(record.channel, record.audience_record, record.recipient)
    sim_mode = record.distribution_job.simulation_mode or 'NORMAL'
    adapter = get_channel_adapter(record.channel.medium_code)
    result = adapter.deliver(
        subject=record.rendered_subject,
        body=record.rendered_body,
        target_address=target_address,
        simulation_mode=sim_mode,
        attempt_number=attempt_num,
    )

    now = timezone.now()
    if result.success:
        attempt.status = AttemptStatus.DELIVERED
        attempt.provider_reference = result.provider_reference
        attempt.error_classification = ErrorClassification.NONE
        attempt.retry_eligible = False
        attempt.save(update_fields=['status', 'provider_reference', 'error_classification', 'retry_eligible', 'updated_at'])

        record.status = DeliveryStatus.DELIVERED
        record.attempt_count = attempt_num
        record.provider_reference = result.provider_reference
        record.sent_at = record.sent_at or now
        record.delivered_at = now
        record.error_code = ''
        record.error_message = ''
        record.save(
            update_fields=[
                'status', 'attempt_count', 'provider_reference',
                'sent_at', 'delivered_at', 'error_code', 'error_message', 'updated_at',
            ]
        )
        record.distribution_job.refresh_counters()
        return

    # Failure path
    can_retry = bool(result.retry_eligible and attempt_num < record.max_attempts)
    backoff_seconds = min(5 * (2 ** (attempt_num - 1)), 60) if can_retry else None

    attempt.status = AttemptStatus.FAILED if result.terminal_status != 'BOUNCED' else AttemptStatus.BOUNCED
    attempt.provider_reference = result.provider_reference
    attempt.error_classification = result.error_classification
    attempt.error_message = result.error_message
    attempt.retry_eligible = can_retry
    attempt.next_retry_at = (now + timedelta(seconds=backoff_seconds)) if backoff_seconds else None
    attempt.save(
        update_fields=[
            'status', 'provider_reference', 'error_classification',
            'error_message', 'retry_eligible', 'next_retry_at', 'updated_at',
        ]
    )

    record.attempt_count = attempt_num
    record.provider_reference = result.provider_reference
    record.error_code = result.error_code
    record.error_message = result.error_message

    if can_retry:
        record.status = DeliveryStatus.QUEUED
        record.save(update_fields=['status', 'attempt_count', 'provider_reference', 'error_code', 'error_message', 'updated_at'])
        record.distribution_job.refresh_counters()
        raise self.retry(countdown=backoff_seconds, exc=RuntimeError(result.error_message))

    record.status = result.terminal_status if result.terminal_status in (DeliveryStatus.FAILED, DeliveryStatus.BOUNCED) else DeliveryStatus.FAILED
    record.failed_at = now
    record.save(
        update_fields=['status', 'attempt_count', 'provider_reference', 'error_code', 'error_message', 'failed_at', 'updated_at']
    )
    record.distribution_job.refresh_counters()


@shared_task
def dispatch_due_scheduled_jobs():
    """Periodic helper to trigger any SCHEDULED DistributionJobs whose scheduled_at has arrived."""
    due_jobs = DistributionJob.objects.filter(
        status=DistributionJobStatus.SCHEDULED,
        scheduled_at__lte=timezone.now(),
    )
    dispatched = 0
    for job in due_jobs:
        execute_distribution_job.delay(str(job.id))
        dispatched += 1
    return dispatched
