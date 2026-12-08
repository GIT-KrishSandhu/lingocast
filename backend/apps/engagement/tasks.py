import logging
from celery import shared_task
from django.utils import timezone
from apps.ai.services import AIServiceClient, AITransientError, AIPermanentError
from apps.core.languages import normalize_language_code
from apps.engagement.models import (
    RecipientFeedback,
    FeedbackAnalysis,
    FeedbackAnalysisStatus,
    FeedbackSentiment,
    compute_feedback_content_hash,
)

logger = logging.getLogger('lingocast.apps.engagement.tasks')


def map_ai_sentiment_to_label(sentiment: str, sentiment_score: float | None) -> str:
    upper = (sentiment or '').strip().upper()
    if upper == 'POSITIVE' or (sentiment_score is not None and sentiment_score >= 0.25):
        return FeedbackSentiment.POSITIVE
    if upper in ('NEGATIVE', 'CRITICAL') or (sentiment_score is not None and sentiment_score <= -0.15):
        return FeedbackSentiment.NEGATIVE
    return FeedbackSentiment.NEUTRAL


@shared_task(bind=True, max_retries=3, default_retry_delay=5, soft_time_limit=60, time_limit=90)
def analyze_feedback_sentiment(self, feedback_id: str, force: bool = False):
    """
    Asynchronously analyzes recipient feedback free-text using FastAPI
    POST /api/v1/analyze/sentiment-tone without sending PII.
    """
    try:
        feedback = RecipientFeedback.objects.get(id=feedback_id)
    except RecipientFeedback.DoesNotExist:
        logger.warning('RecipientFeedback %s does not exist. Skipping sentiment analysis.', feedback_id)
        return

    analysis, _ = FeedbackAnalysis.objects.get_or_create(feedback=feedback)
    cleaned_text = (feedback.comment or '').strip()
    lang_code = normalize_language_code(feedback.language) or 'en'
    content_hash = compute_feedback_content_hash(cleaned_text, lang_code)

    if not cleaned_text:
        analysis.status = FeedbackAnalysisStatus.SKIPPED
        analysis.sentiment_label = None
        analysis.sentiment_score = None
        analysis.detected_tone = ''
        analysis.urgency_level = ''
        analysis.content_hash = content_hash
        analysis.error_message = 'No free-text comment provided.'
        analysis.analyzed_at = timezone.now()
        analysis.save()
        return

    if (
        not force
        and analysis.status == FeedbackAnalysisStatus.COMPLETED
        and analysis.content_hash == content_hash
    ):
        logger.info('FeedbackAnalysis for %s already COMPLETED for unchanged content.', feedback_id)
        return

    analysis.status = FeedbackAnalysisStatus.PROCESSING
    analysis.attempt_count = (analysis.attempt_count or 0) + 1
    analysis.error_message = ''
    analysis.save(update_fields=['status', 'attempt_count', 'error_message', 'updated_at'])

    # Treat feedback strictly as untrusted plain text; strip PII by sending only text & language.
    payload = {
        'text': cleaned_text[:2000],
        'language': lang_code,
    }

    client = AIServiceClient(timeout=20)
    try:
        result = client.analyze_sentiment(payload)
        raw_sentiment = result.get('sentiment', 'NEUTRAL')
        raw_score = result.get('sentiment_score')
        analysis.status = FeedbackAnalysisStatus.COMPLETED
        analysis.sentiment_label = map_ai_sentiment_to_label(raw_sentiment, raw_score)
        analysis.sentiment_score = raw_score
        analysis.detected_tone = str(result.get('detected_tone') or '')[:100]
        analysis.urgency_level = str(result.get('urgency_level') or '')[:30]
        analysis.content_hash = content_hash
        analysis.raw_response = {
            'sentiment': raw_sentiment,
            'sentiment_score': raw_score,
            'detected_tone': analysis.detected_tone,
            'urgency_level': analysis.urgency_level,
            'reading_ease_score': result.get('reading_ease_score'),
            'reading_level': result.get('reading_level'),
        }
        analysis.error_message = ''
        analysis.analyzed_at = timezone.now()
        analysis.save()
    except AITransientError as exc:
        logger.warning('Transient AI error analyzing feedback %s (attempt %s): %s', feedback_id, analysis.attempt_count, exc)
        if self.request.retries < self.max_retries:
            countdown = min(5 * (2 ** self.request.retries), 30)
            raise self.retry(exc=exc, countdown=countdown)
        analysis.status = FeedbackAnalysisStatus.FAILED
        analysis.error_message = str(exc)[:1000]
        analysis.analyzed_at = timezone.now()
        analysis.save(update_fields=['status', 'error_message', 'analyzed_at', 'updated_at'])
    except (AIPermanentError, Exception) as exc:
        logger.warning('Failed to analyze feedback %s: %s', feedback_id, exc)
        analysis.status = FeedbackAnalysisStatus.FAILED
        analysis.error_message = str(exc)[:1000]
        analysis.analyzed_at = timezone.now()
        analysis.save(update_fields=['status', 'error_message', 'analyzed_at', 'updated_at'])
