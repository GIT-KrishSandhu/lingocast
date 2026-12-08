from django.contrib import admin
from apps.engagement.models import EngagementEvent, RecipientFeedback, FeedbackAnalysis


@admin.register(EngagementEvent)
class EngagementEventAdmin(admin.ModelAdmin):
    list_display = ('id', 'event_type', 'campaign', 'organization', 'recipient', 'occurred_at')
    list_filter = ('event_type', 'organization')
    search_fields = ('campaign__title', 'recipient__email')


@admin.register(RecipientFeedback)
class RecipientFeedbackAdmin(admin.ModelAdmin):
    list_display = ('id', 'category', 'campaign', 'organization', 'recipient', 'language', 'created_at')
    list_filter = ('category', 'organization', 'language')
    search_fields = ('campaign__title', 'recipient__email', 'comment')


@admin.register(FeedbackAnalysis)
class FeedbackAnalysisAdmin(admin.ModelAdmin):
    list_display = ('id', 'feedback', 'status', 'sentiment_label', 'sentiment_score', 'analyzed_at')
    list_filter = ('status', 'sentiment_label')
