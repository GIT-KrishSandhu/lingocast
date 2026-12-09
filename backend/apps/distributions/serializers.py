from django.utils import timezone
from rest_framework import serializers
from apps.channels.models import Channel, ChannelStatus
from apps.distributions.models import DistributionJob, DeliveryRecord, DeliveryAttempt
from apps.distributions.whatsapp import validate_whatsapp_template_config


class CreateDistributionJobSerializer(serializers.Serializer):
    channel_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        required=True,
    )
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True)
    idempotency_key = serializers.CharField(required=False, allow_blank=True, max_length=255)
    simulation_mode = serializers.ChoiceField(
        choices=['NORMAL', 'SIMULATE_TRANSIENT', 'SIMULATE_PERMANENT'],
        required=False,
        default='NORMAL',
    )
    whatsapp_template = serializers.JSONField(required=False, allow_null=True)

    def validate_whatsapp_template(self, value):
        if value in (None, {}):
            return None
        cleaned, err = validate_whatsapp_template_config(value)
        if err:
            raise serializers.ValidationError(err)
        return cleaned

    def validate_scheduled_at(self, value):
        if value and value < timezone.now() - timezone.timedelta(minutes=1):
            raise serializers.ValidationError('scheduled_at cannot be in the past.')
        return value


class RescheduleDistributionJobSerializer(serializers.Serializer):
    scheduled_at = serializers.DateTimeField(required=True)

    def validate_scheduled_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError('New scheduled_at must be in the future.')
        return value


class DistributionJobChannelSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Channel
        fields = ['id', 'name', 'channel_type', 'medium_code', 'visibility']


class DistributionJobSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    channels = DistributionJobChannelSummarySerializer(many=True, read_only=True)
    created_by_name = serializers.CharField(source='created_by_membership.staff_user.full_name', read_only=True, default='Staff')

    class Meta:
        model = DistributionJob
        fields = [
            'id',
            'organization',
            'campaign',
            'campaign_title',
            'channels',
            'status',
            'scheduled_at',
            'started_at',
            'completed_at',
            'cancelled_at',
            'simulation_mode',
            'total_targets',
            'queued_count',
            'sent_count',
            'delivered_count',
            'failed_count',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class DeliveryAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryAttempt
        fields = [
            'id',
            'delivery_record',
            'attempt_number',
            'status',
            'provider_reference',
            'error_classification',
            'error_message',
            'retry_eligible',
            'next_retry_at',
            'attempted_at',
        ]
        read_only_fields = fields


class DeliveryRecordSerializer(serializers.ModelSerializer):
    channel_name = serializers.CharField(source='channel.name', read_only=True)
    medium_code = serializers.CharField(source='channel.medium_code', read_only=True)
    recipient_email = serializers.SerializerMethodField()
    recipient_name = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryRecord
        fields = [
            'id',
            'distribution_job',
            'campaign',
            'channel',
            'channel_name',
            'medium_code',
            'audience_record',
            'recipient',
            'recipient_name',
            'recipient_email',
            'delivered_language',
            'rendered_subject',
            'rendered_body',
            'status',
            'attempt_count',
            'max_attempts',
            'provider_reference',
            'error_code',
            'error_message',
            'queued_at',
            'sent_at',
            'delivered_at',
            'read_at',
            'failed_at',
        ]
        read_only_fields = fields

    def get_recipient_email(self, obj):
        if obj.recipient_id:
            return obj.recipient.email
        if obj.audience_record_id:
            return obj.audience_record.email
        return None

    def get_recipient_name(self, obj):
        if obj.recipient_id:
            return obj.recipient.full_name
        if obj.audience_record_id:
            return obj.audience_record.full_name
        return None
