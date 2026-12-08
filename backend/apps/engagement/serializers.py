from rest_framework import serializers
from apps.engagement.models import (
    EngagementEvent,
    EngagementEventType,
    RecipientFeedback,
    FeedbackCategory,
    FeedbackAnalysis,
)


def sanitize_event_metadata(raw_metadata) -> dict:
    if not isinstance(raw_metadata, dict):
        return {}
    allowed_keys = {'channel_medium', 'language', 'target_label', 'source', 'action_label'}
    cleaned = {}
    for key in allowed_keys:
        if key in raw_metadata and raw_metadata[key] is not None:
            cleaned[key] = str(raw_metadata[key])[:120]
    return cleaned


class EngagementEventCreateSerializer(serializers.Serializer):
    event_type = serializers.ChoiceField(choices=EngagementEventType.choices)
    delivery_id = serializers.UUIDField(required=False, allow_null=True)
    campaign_id = serializers.UUIDField(required=False, allow_null=True)
    dedup_key = serializers.CharField(required=False, allow_blank=True, max_length=128)
    metadata = serializers.JSONField(required=False, default=dict)

    def validate(self, attrs):
        if not attrs.get('delivery_id') and not attrs.get('campaign_id'):
            raise serializers.ValidationError('Either delivery_id or campaign_id is required.')
        attrs['metadata'] = sanitize_event_metadata(attrs.get('metadata'))
        dedup_key = (attrs.get('dedup_key') or '').strip()
        attrs['dedup_key'] = dedup_key or None
        return attrs


class EngagementEventSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    channel_medium = serializers.SerializerMethodField()

    class Meta:
        model = EngagementEvent
        fields = [
            'id',
            'organization',
            'campaign',
            'campaign_title',
            'delivery_record',
            'legacy_delivery_record',
            'channel',
            'channel_medium',
            'recipient',
            'event_type',
            'occurred_at',
            'metadata',
            'created_at',
        ]
        read_only_fields = fields

    def get_channel_medium(self, obj):
        if obj.channel_id:
            return obj.channel.medium_code or obj.channel.channel_type
        if obj.legacy_delivery_record_id:
            return obj.legacy_delivery_record.channel_medium
        return obj.metadata.get('channel_medium') if isinstance(obj.metadata, dict) else None


class FeedbackAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeedbackAnalysis
        fields = [
            'id',
            'status',
            'sentiment_label',
            'sentiment_score',
            'detected_tone',
            'urgency_level',
            'error_message',
            'attempt_count',
            'analyzed_at',
            'updated_at',
        ]
        read_only_fields = fields


class RecipientFeedbackCreateSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=FeedbackCategory.choices, default=FeedbackCategory.GENERAL)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=2000, default='')
    delivery_id = serializers.UUIDField(required=False, allow_null=True)
    campaign_id = serializers.UUIDField(required=False, allow_null=True)
    language = serializers.CharField(required=False, allow_blank=True, max_length=20, default='')
    client_submission_id = serializers.CharField(required=False, allow_blank=True, max_length=128)

    def validate(self, attrs):
        if not attrs.get('delivery_id') and not attrs.get('campaign_id'):
            raise serializers.ValidationError('Either delivery_id or campaign_id is required.')
        attrs['comment'] = (attrs.get('comment') or '').strip()
        sub_id = (attrs.get('client_submission_id') or '').strip()
        attrs['client_submission_id'] = sub_id or None
        return attrs


class RecipientFeedbackSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    organization_name = serializers.CharField(source='organization.name', read_only=True)
    analysis = FeedbackAnalysisSerializer(read_only=True)

    class Meta:
        model = RecipientFeedback
        fields = [
            'id',
            'organization',
            'organization_name',
            'campaign',
            'campaign_title',
            'delivery_record',
            'legacy_delivery_record',
            'category',
            'comment',
            'language',
            'analysis',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class StaffRecipientFeedbackSerializer(RecipientFeedbackSerializer):
    recipient_email = serializers.CharField(source='recipient.email', read_only=True)
    recipient_name = serializers.CharField(source='recipient.full_name', read_only=True)

    class Meta(RecipientFeedbackSerializer.Meta):
        fields = RecipientFeedbackSerializer.Meta.fields + [
            'recipient',
            'recipient_email',
            'recipient_name',
        ]
        read_only_fields = fields
