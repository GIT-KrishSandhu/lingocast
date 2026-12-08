from datetime import datetime, time
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError
from apps.core.languages import get_language_display_name, normalize_language_code
from apps.campaigns.models import Campaign, CampaignContent
from apps.distributions.models import DeliveryRecord, DeliveryStatus
from apps.engagement.models import (
    EngagementEvent,
    EngagementEventType,
    RecipientFeedback,
    FeedbackCategory,
    FeedbackAnalysisStatus,
    FeedbackSentiment,
)


def parse_analytics_date_range(start_raw: str | None, end_raw: str | None):
    start_dt = None
    end_dt = None
    tz = timezone.get_current_timezone()

    if start_raw:
        parsed = parse_date(start_raw.strip())
        if not parsed:
            raise ValidationError({'start_date': 'Invalid date format. Expected YYYY-MM-DD.'})
        start_dt = timezone.make_aware(datetime.combine(parsed, time.min), tz)

    if end_raw:
        parsed = parse_date(end_raw.strip())
        if not parsed:
            raise ValidationError({'end_date': 'Invalid date format. Expected YYYY-MM-DD.'})
        end_dt = timezone.make_aware(datetime.combine(parsed, time.max), tz)

    if start_dt and end_dt and start_dt > end_dt:
        raise ValidationError({'date_range': 'start_date cannot be after end_date.'})

    return start_dt, end_dt


def _pct(numerator: int, denominator: int) -> float:
    if not denominator:
        return 0.0
    return round((numerator / denominator) * 100.0, 2)


def build_analytics_payload(
    *,
    organization,
    campaign: Campaign | None = None,
    start_dt: datetime | None = None,
    end_dt: datetime | None = None,
) -> dict:
    del_qs = DeliveryRecord.objects.filter(organization=organization)
    eng_qs = EngagementEvent.objects.filter(organization=organization)
    fb_qs = RecipientFeedback.objects.filter(organization=organization)
    content_qs = CampaignContent.objects.filter(campaign__organization=organization)

    if campaign is not None:
        del_qs = del_qs.filter(campaign=campaign)
        eng_qs = eng_qs.filter(campaign=campaign)
        fb_qs = fb_qs.filter(campaign=campaign)
        content_qs = content_qs.filter(campaign=campaign)

    if start_dt is not None:
        del_qs = del_qs.filter(created_at__gte=start_dt)
        eng_qs = eng_qs.filter(occurred_at__gte=start_dt)
        fb_qs = fb_qs.filter(created_at__gte=start_dt)

    if end_dt is not None:
        del_qs = del_qs.filter(created_at__lte=end_dt)
        eng_qs = eng_qs.filter(occurred_at__lte=end_dt)
        fb_qs = fb_qs.filter(created_at__lte=end_dt)

    # 1. Delivery Metrics (aggregated at DeliveryRecord level; retry attempts never double-counted)
    del_agg = del_qs.aggregate(
        total_intended=Count('id'),
        delivered_count=Count('id', filter=Q(status__in=[DeliveryStatus.DELIVERED, DeliveryStatus.READ])),
        failed_count=Count('id', filter=Q(status__in=[DeliveryStatus.FAILED, DeliveryStatus.BOUNCED])),
        pending_count=Count('id', filter=Q(status__in=[DeliveryStatus.QUEUED, DeliveryStatus.SENT])),
    )
    total_intended = del_agg['total_intended'] or 0
    delivered_count = del_agg['delivered_count'] or 0
    failed_count = del_agg['failed_count'] or 0
    pending_count = del_agg['pending_count'] or 0

    # 2. Engagement Metrics (from persisted EngagementEvent)
    event_counts_raw = eng_qs.values('event_type').annotate(count=Count('id'))
    event_counts = {row['event_type']: row['count'] for row in event_counts_raw}

    total_events = sum(event_counts.values())
    unique_engaged_recipients = (
        eng_qs.exclude(recipient_id__isnull=True).values('recipient_id').distinct().count()
    )

    opens = event_counts.get(EngagementEventType.OPEN, 0)
    clicks = event_counts.get(EngagementEventType.CLICK, 0)
    responses = event_counts.get(EngagementEventType.RESPONSE, 0)
    participations = event_counts.get(EngagementEventType.PARTICIPATION, 0)
    views = event_counts.get(EngagementEventType.VIEW, 0)

    # Genuine OPEN & CLICK unique delivery/recipient counts for honest Open Rate & CTR
    unique_open_m3 = eng_qs.filter(
        event_type=EngagementEventType.OPEN, delivery_record_id__isnull=False
    ).values('delivery_record_id').distinct().count()
    unique_open_legacy = eng_qs.filter(
        event_type=EngagementEventType.OPEN, legacy_delivery_record_id__isnull=False
    ).values('legacy_delivery_record_id').distinct().count()
    unique_open_unlinked = eng_qs.filter(
        event_type=EngagementEventType.OPEN,
        delivery_record_id__isnull=True,
        legacy_delivery_record_id__isnull=True,
    ).count()
    unique_opens = unique_open_m3 + unique_open_legacy + unique_open_unlinked

    unique_click_m3 = eng_qs.filter(
        event_type=EngagementEventType.CLICK, delivery_record_id__isnull=False
    ).values('delivery_record_id').distinct().count()
    unique_click_legacy = eng_qs.filter(
        event_type=EngagementEventType.CLICK, legacy_delivery_record_id__isnull=False
    ).values('legacy_delivery_record_id').distinct().count()
    unique_click_unlinked = eng_qs.filter(
        event_type=EngagementEventType.CLICK,
        delivery_record_id__isnull=True,
        legacy_delivery_record_id__isnull=True,
    ).count()
    unique_clicks = unique_click_m3 + unique_click_legacy + unique_click_unlinked

    # 3. Engagement Trends over time (by occurred_at date)
    trend_rows = (
        eng_qs.annotate(date=TruncDate('occurred_at'))
        .values('date', 'event_type')
        .annotate(count=Count('id'))
        .order_by('date')
    )
    trend_map: dict[str, dict] = {}
    for row in trend_rows:
        d = row['date']
        if not d:
            continue
        key = d.isoformat()
        if key not in trend_map:
            trend_map[key] = {
                'date': key,
                'total': 0,
                'OPEN': 0,
                'CLICK': 0,
                'RESPONSE': 0,
                'PARTICIPATION': 0,
                'VIEW': 0,
            }
        etype = row['event_type']
        cnt = row['count'] or 0
        trend_map[key][etype] = cnt
        trend_map[key]['total'] += cnt

    # 4. Channel-wise Reach
    channel_del_rows = (
        del_qs.values(
            'channel_id',
            'channel__name',
            'channel__medium_code',
            'channel__channel_type',
        )
        .annotate(
            intended_count=Count('id'),
            delivered_count=Count('id', filter=Q(status__in=[DeliveryStatus.DELIVERED, DeliveryStatus.READ])),
            failed_count=Count('id', filter=Q(status__in=[DeliveryStatus.FAILED, DeliveryStatus.BOUNCED])),
            pending_count=Count('id', filter=Q(status__in=[DeliveryStatus.QUEUED, DeliveryStatus.SENT])),
        )
        .order_by('-intended_count', 'channel__name')
    )
    channel_eng_rows = (
        eng_qs.exclude(channel_id__isnull=True)
        .values('channel_id')
        .annotate(
            open_count=Count('id', filter=Q(event_type=EngagementEventType.OPEN)),
            click_count=Count('id', filter=Q(event_type=EngagementEventType.CLICK)),
            participation_count=Count('id', filter=Q(event_type=EngagementEventType.PARTICIPATION)),
            response_count=Count('id', filter=Q(event_type=EngagementEventType.RESPONSE)),
        )
    )
    eng_by_channel = {str(r['channel_id']): r for r in channel_eng_rows}

    channel_reach = []
    for row in channel_del_rows:
        cid = str(row['channel_id'])
        c_eng = eng_by_channel.get(cid, {})
        c_intended = row['intended_count'] or 0
        c_delivered = row['delivered_count'] or 0
        channel_reach.append({
            'channel_id': cid,
            'channel_name': row['channel__name'],
            'medium_code': row['channel__medium_code'] or row['channel__channel_type'],
            'intended_count': c_intended,
            'delivered_count': c_delivered,
            'failed_count': row['failed_count'] or 0,
            'pending_count': row['pending_count'] or 0,
            'delivery_success_rate': _pct(c_delivered, c_intended),
            'open_count': c_eng.get('open_count', 0),
            'click_count': c_eng.get('click_count', 0),
            'participation_count': c_eng.get('participation_count', 0),
            'response_count': c_eng.get('response_count', 0),
            'simulated': True,
        })

    # 5. Language-wise Analytics (explicitly tracks DeliveryRecord.delivered_language, RecipientFeedback.language, CampaignContent.language)
    lang_map: dict[str, dict] = {}

    def _ensure_lang(raw_code: str | None) -> str:
        norm = normalize_language_code(raw_code) if raw_code else None
        key = norm or 'unknown'
        if key not in lang_map:
            lang_map[key] = {
                'language': key,
                'language_name': 'Unknown' if key == 'unknown' else get_language_display_name(key),
                'intended_deliveries': 0,
                'delivered_count': 0,
                'failed_count': 0,
                'feedback_count': 0,
                'positive_feedback': 0,
                'neutral_feedback': 0,
                'negative_feedback': 0,
                'content_variants_count': 0,
            }
        return key

    for row in del_qs.values('delivered_language').annotate(
        intended=Count('id'),
        delivered=Count('id', filter=Q(status__in=[DeliveryStatus.DELIVERED, DeliveryStatus.READ])),
        failed=Count('id', filter=Q(status__in=[DeliveryStatus.FAILED, DeliveryStatus.BOUNCED])),
    ):
        key = _ensure_lang(row['delivered_language'])
        lang_map[key]['intended_deliveries'] += row['intended'] or 0
        lang_map[key]['delivered_count'] += row['delivered'] or 0
        lang_map[key]['failed_count'] += row['failed'] or 0

    for row in fb_qs.values('language').annotate(
        total=Count('id'),
        pos=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.COMPLETED, analysis__sentiment_label=FeedbackSentiment.POSITIVE)),
        neu=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.COMPLETED, analysis__sentiment_label=FeedbackSentiment.NEUTRAL)),
        neg=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.COMPLETED, analysis__sentiment_label=FeedbackSentiment.NEGATIVE)),
    ):
        key = _ensure_lang(row['language'])
        lang_map[key]['feedback_count'] += row['total'] or 0
        lang_map[key]['positive_feedback'] += row['pos'] or 0
        lang_map[key]['neutral_feedback'] += row['neu'] or 0
        lang_map[key]['negative_feedback'] += row['neg'] or 0

    for row in content_qs.values('language').annotate(cnt=Count('id')):
        key = _ensure_lang(row['language'])
        lang_map[key]['content_variants_count'] += row['cnt'] or 0

    language_breakdown = sorted(
        lang_map.values(),
        key=lambda x: (-(x['intended_deliveries'] + x['feedback_count'] + x['content_variants_count']), x['language']),
    )

    # 6. Feedback & Sentiment Breakdown (separating completed vs pending/skipped/failed)
    fb_agg = fb_qs.aggregate(
        total_feedback=Count('id'),
        general=Count('id', filter=Q(category=FeedbackCategory.GENERAL)),
        question=Count('id', filter=Q(category=FeedbackCategory.QUESTION)),
        complaint=Count('id', filter=Q(category=FeedbackCategory.COMPLAINT)),
        suggestion=Count('id', filter=Q(category=FeedbackCategory.SUGGESTION)),
        completed=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.COMPLETED)),
        positive=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.COMPLETED, analysis__sentiment_label=FeedbackSentiment.POSITIVE)),
        neutral=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.COMPLETED, analysis__sentiment_label=FeedbackSentiment.NEUTRAL)),
        negative=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.COMPLETED, analysis__sentiment_label=FeedbackSentiment.NEGATIVE)),
        pending=Count('id', filter=Q(analysis__status__in=[FeedbackAnalysisStatus.PENDING, FeedbackAnalysisStatus.PROCESSING])),
        skipped=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.SKIPPED)),
        failed=Count('id', filter=Q(analysis__status=FeedbackAnalysisStatus.FAILED)),
    )
    total_feedback = fb_agg['total_feedback'] or 0
    completed_sentiment = fb_agg['completed'] or 0

    return {
        'scope': {
            'organization_id': str(organization.id),
            'organization_name': organization.name,
            'campaign_id': str(campaign.id) if campaign else None,
            'campaign_title': campaign.title if campaign else None,
            'start_date': start_dt.date().isoformat() if start_dt else None,
            'end_date': end_dt.date().isoformat() if end_dt else None,
        },
        'delivery_metrics': {
            'total_intended': total_intended,
            'delivered_count': delivered_count,
            'failed_count': failed_count,
            'pending_count': pending_count,
            'delivery_success_rate': _pct(delivered_count, total_intended),
            'denominator': total_intended,
            'simulated_only': True,
        },
        'engagement_metrics': {
            'total_events': total_events,
            'unique_engaged_recipients': unique_engaged_recipients,
            'views': views,
            'opens': opens,
            'clicks': clicks,
            'responses': responses,
            'participations': participations,
            'unique_opens': unique_opens,
            'unique_clicks': unique_clicks,
            'open_rate': _pct(unique_opens, delivered_count),
            'open_rate_denominator': delivered_count,
            'click_through_rate': _pct(unique_clicks, delivered_count),
            'ctr_denominator': delivered_count,
        },
        'engagement_trends': list(trend_map.values()),
        'channel_reach': channel_reach,
        'language_analytics': {
            'delivery_language_field': 'DeliveryRecord.delivered_language',
            'feedback_language_field': 'RecipientFeedback.language',
            'items': language_breakdown,
        },
        'feedback_sentiment': {
            'total_feedback': total_feedback,
            'by_category': {
                'GENERAL': fb_agg['general'] or 0,
                'QUESTION': fb_agg['question'] or 0,
                'COMPLAINT': fb_agg['complaint'] or 0,
                'SUGGESTION': fb_agg['suggestion'] or 0,
            },
            'sentiment': {
                'completed_count': completed_sentiment,
                'positive': fb_agg['positive'] or 0,
                'neutral': fb_agg['neutral'] or 0,
                'negative': fb_agg['negative'] or 0,
                'pending': fb_agg['pending'] or 0,
                'skipped': fb_agg['skipped'] or 0,
                'failed': fb_agg['failed'] or 0,
                'coverage_pct': _pct(completed_sentiment, total_feedback),
            },
        },
    }
