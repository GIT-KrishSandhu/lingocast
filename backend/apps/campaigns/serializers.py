from rest_framework import serializers
from django.utils import timezone
from apps.campaigns.models import (
    Campaign,
    CampaignSegment,
    CampaignAssignment,
    CampaignTemplate,
    CampaignContent,
    CampaignDeliveryRecord,
    CampaignType,
    CampaignStatus,
)
from apps.segments.models import AudienceSegment
from apps.organizations.models import OrganizationMembership
from apps.core.languages import normalize_language_code, get_language_display_name


class CampaignSegmentDetailSerializer(serializers.ModelSerializer):
    matching_count = serializers.SerializerMethodField()

    class Meta:
        model = AudienceSegment
        fields = ['id', 'name', 'description', 'matching_count']

    def get_matching_count(self, obj):
        try:
            from apps.segments.evaluator import validate_and_build_q_object
            from apps.audience.models import AudienceRecord
            q = validate_and_build_q_object(obj.criteria)
            return AudienceRecord.objects.filter(organization=obj.organization).filter(q).count()
        except Exception:
            return 0


class CampaignAssignmentDetailSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source='staff_user.id', read_only=True)
    email = serializers.EmailField(source='staff_user.email', read_only=True)
    full_name = serializers.CharField(source='staff_user.full_name', read_only=True)
    role = serializers.CharField(read_only=True)

    class Meta:
        model = OrganizationMembership
        fields = ['id', 'user_id', 'email', 'full_name', 'role']


class CampaignContentSerializer(serializers.ModelSerializer):
    approved_by_name = serializers.CharField(source='approved_by_membership.staff_user.full_name', read_only=True)

    class Meta:
        model = CampaignContent
        fields = [
            'id',
            'campaign',
            'parent_content',
            'language',
            'subject',
            'content',
            'content_status',
            'approval_status',
            'compliance_status',
            'quality_score',
            'quality_metadata',
            'approved_by_membership',
            'approved_by_name',
            'reviewed_at',
            'review_feedback',
            'demographic_target',
            'whatsapp_template_config',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'campaign', 'created_at', 'updated_at']

    def validate_language(self, value):
        cleaned = (value or '').strip()
        if not normalize_language_code(cleaned):
            raise serializers.ValidationError(f"Language '{value}' is not in the supported LingoCast catalog.")
        return cleaned


class CampaignDeliveryRecordSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)
    organization_name = serializers.CharField(source='organization.name', read_only=True)
    recipient_email = serializers.EmailField(source='recipient.email', read_only=True, allow_null=True)
    recipient_name = serializers.CharField(source='recipient.full_name', read_only=True, allow_null=True)
    audience_email = serializers.EmailField(source='audience_record.email', read_only=True, allow_null=True)
    audience_name = serializers.CharField(source='audience_record.full_name', read_only=True, allow_null=True)
    sent_by_name = serializers.CharField(source='sent_by_membership.staff_user.full_name', read_only=True)

    class Meta:
        model = CampaignDeliveryRecord
        fields = [
            'id',
            'organization',
            'organization_name',
            'campaign',
            'campaign_title',
            'campaign_content',
            'audience_record',
            'audience_email',
            'audience_name',
            'recipient',
            'recipient_email',
            'recipient_name',
            'channel_medium',
            'delivered_language',
            'delivered_subject',
            'delivered_body',
            'status',
            'sent_by_name',
            'sent_at',
            'read_at',
        ]
        read_only_fields = fields


class CampaignTemplateDetailSerializer(serializers.ModelSerializer):
    template_name = serializers.CharField(source='template.name', read_only=True)
    category = serializers.CharField(source='template.category', read_only=True)
    language = serializers.CharField(source='template.language', read_only=True)

    class Meta:
        model = CampaignTemplate
        fields = ['id', 'campaign', 'template', 'template_name', 'category', 'language', 'selected_at']
        read_only_fields = ['id', 'campaign', 'selected_at']


class CampaignSerializer(serializers.ModelSerializer):
    segment_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False,
        default=list
    )
    segments = CampaignSegmentDetailSerializer(many=True, read_only=True)
    assignments = CampaignAssignmentDetailSerializer(source='assigned_memberships', many=True, read_only=True)
    contents = CampaignContentSerializer(many=True, read_only=True)
    selected_templates = CampaignTemplateDetailSerializer(source='campaign_templates', many=True, read_only=True)
    created_by_name = serializers.CharField(source='created_by_membership.staff_user.full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by_membership.staff_user.full_name', read_only=True)

    class Meta:
        model = Campaign
        fields = [
            'id',
            'organization',
            'title',
            'description',
            'campaign_type',
            'objectives',
            'starts_at',
            'ends_at',
            'status',
            'created_by_membership',
            'created_by_name',
            'approved_by_membership',
            'approved_by_name',
            'rejection_reason',
            'reviewed_at',
            'segment_ids',
            'segments',
            'assignments',
            'contents',
            'selected_templates',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'organization',
            'status',
            'created_by_membership',
            'created_by_name',
            'approved_by_membership',
            'approved_by_name',
            'rejection_reason',
            'reviewed_at',
            'segments',
            'assignments',
            'contents',
            'selected_templates',
            'created_at',
            'updated_at',
        ]

    def validate(self, attrs):
        starts_at = attrs.get('starts_at')
        ends_at = attrs.get('ends_at')

        # When updating, fall back to existing instance values
        if self.instance:
            if starts_at is None:
                starts_at = self.instance.starts_at
            if ends_at is None:
                ends_at = self.instance.ends_at

        if starts_at and ends_at and ends_at < starts_at:
            raise serializers.ValidationError({
                'ends_at': 'End date and time cannot be earlier than start date and time.'
            })

        # Validate that all segment_ids belong to the active organization
        segment_ids = attrs.get('segment_ids', None)
        if segment_ids is not None:
            request = self.context.get('request')
            active_org = getattr(request, 'active_organization', None)
            if active_org:
                existing_count = AudienceSegment.objects.filter(
                    id__in=segment_ids,
                    organization=active_org
                ).count()
                if existing_count != len(segment_ids):
                    raise serializers.ValidationError({
                        'segment_ids': 'One or more selected segments do not exist in the active organization.'
                    })

        return attrs

    def create(self, validated_data):
        segment_ids = validated_data.pop('segment_ids', [])
        request = self.context.get('request')
        active_org = getattr(request, 'active_organization', None)
        membership = getattr(request, 'active_membership', None)

        campaign = Campaign.objects.create(
            organization=active_org,
            created_by_membership=membership,
            status=CampaignStatus.DRAFT,
            **validated_data
        )

        if segment_ids:
            segments = AudienceSegment.objects.filter(id__in=segment_ids, organization=active_org)
            for seg in segments:
                CampaignSegment.objects.create(campaign=campaign, segment=seg)

        return campaign

    def update(self, instance, validated_data):
        if instance.status not in [CampaignStatus.DRAFT, CampaignStatus.REJECTED]:
            raise serializers.ValidationError(
                f"Campaign cannot be edited while in '{instance.status}' status. Only DRAFT or REJECTED campaigns can be edited."
            )

        segment_ids = validated_data.pop('segment_ids', None)
        request = self.context.get('request')
        active_org = getattr(request, 'active_organization', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if segment_ids is not None:
            CampaignSegment.objects.filter(campaign=instance).delete()
            segments = AudienceSegment.objects.filter(id__in=segment_ids, organization=active_org)
            for seg in segments:
                CampaignSegment.objects.create(campaign=instance, segment=seg)

        return instance


class RejectCampaignSerializer(serializers.Serializer):
    reason = serializers.CharField(required=True, min_length=3, max_length=1000)


class CampaignAssignmentSerializer(serializers.Serializer):
    membership_id = serializers.UUIDField(required=True)


class SelectTemplateSerializer(serializers.Serializer):
    template_id = serializers.UUIDField(required=True)

