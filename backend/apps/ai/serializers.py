from rest_framework import serializers
from apps.ai.models import AITask, AITaskType, AITaskStatus
from apps.campaigns.models import Campaign, CampaignContent


class CreateAITaskSerializer(serializers.Serializer):
    """Payload to initiate an asynchronous AI content generation or translation task."""
    campaign_id = serializers.UUIDField(required=True)
    task_type = serializers.ChoiceField(
        choices=AITaskType.choices,
        default=AITaskType.CONTENT_GENERATION
    )
    campaign_content_id = serializers.UUIDField(required=False, allow_null=True)
    idempotency_key = serializers.CharField(required=False, allow_blank=True, max_length=255)
    input_parameters = serializers.DictField(required=False, default=dict)

    def validate_campaign_id(self, value):
        request = self.context.get('request')
        active_org = getattr(request, 'active_organization', None)

        try:
            campaign = Campaign.objects.get(id=value, organization=active_org)
        except Campaign.DoesNotExist:
            raise serializers.ValidationError("Campaign not found or does not belong to your active organization.")

        return value

    def validate(self, attrs):
        campaign_id = attrs['campaign_id']
        content_id = attrs.get('campaign_content_id')

        if content_id:
            try:
                content = CampaignContent.objects.get(id=content_id, campaign_id=campaign_id)
            except CampaignContent.DoesNotExist:
                raise serializers.ValidationError({
                    'campaign_content_id': "Campaign content not found or does not belong to the selected campaign."
                })

        # Validate task type specific requirements
        task_type = attrs.get('task_type', AITaskType.CONTENT_GENERATION)
        input_params = attrs.get('input_parameters', {})

        if task_type == AITaskType.TRANSLATION:
            if not input_params.get('text') and not content_id:
                raise serializers.ValidationError({
                    'input_parameters': "Translation task requires either 'text' in input_parameters or a valid 'campaign_content_id'."
                })
            if not input_params.get('target_language'):
                raise serializers.ValidationError({
                    'input_parameters': "Translation task requires 'target_language' in input_parameters."
                })

        elif task_type == AITaskType.PERSONALIZATION:
            if not input_params.get('text') and not content_id:
                raise serializers.ValidationError({
                    'input_parameters': "Personalization task requires either 'text' in input_parameters or a valid 'campaign_content_id'."
                })

        elif task_type == AITaskType.COMPLIANCE_VALIDATION:
            if not content_id and not input_params.get('text'):
                raise serializers.ValidationError({
                    'campaign_content_id': "Compliance validation requires a valid 'campaign_content_id' or 'text'."
                })

        return attrs


class AITaskStatusSerializer(serializers.ModelSerializer):
    """Safe status representation for frontend polling, concealing sensitive internals."""
    campaign_id = serializers.UUIDField(source='campaign.id', read_only=True)
    campaign_content_id = serializers.UUIDField(source='campaign_content.id', read_only=True, allow_null=True)

    class Meta:
        model = AITask
        fields = [
            'id',
            'task_type',
            'status',
            'campaign_id',
            'campaign_content_id',
            'result_metadata',
            'error_detail',
            'retry_count',
            'started_at',
            'completed_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class AITaskDetailSerializer(serializers.ModelSerializer):
    """Comprehensive detail representation of an AI task for authorized staff."""
    campaign_id = serializers.UUIDField(source='campaign.id', read_only=True)
    campaign_content_id = serializers.UUIDField(source='campaign_content.id', read_only=True, allow_null=True)

    class Meta:
        model = AITask
        fields = [
            'id',
            'task_type',
            'status',
            'campaign_id',
            'campaign_content_id',
            'idempotency_key',
            'input_parameters',
            'result_metadata',
            'error_detail',
            'retry_count',
            'max_retries',
            'started_at',
            'completed_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

