from rest_framework import serializers
from apps.templates.models import CommunicationTemplate
from apps.core.languages import normalize_language_code
from apps.templates.placeholders import (
    ALLOWED_PLACEHOLDERS,
    extract_placeholders,
    validate_template_placeholders,
    safe_render_template,
)


class CommunicationTemplateSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    placeholders = serializers.ListField(child=serializers.CharField(), read_only=True)

    class Meta:
        model = CommunicationTemplate
        fields = [
            'id',
            'organization',
            'name',
            'description',
            'category',
            'channel_types',
            'language',
            'subject',
            'body_template',
            'placeholders',
            'is_active',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'organization',
            'placeholders',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]

    def validate_name(self, value):
        name_val = value.strip()
        request = self.context.get('request')
        active_org = getattr(request, 'active_organization', None)

        if active_org:
            qs = CommunicationTemplate.objects.filter(
                organization=active_org,
                name__iexact=name_val
            )
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError('A template with this name already exists in your organization.')

        return name_val

    def validate_language(self, value):
        cleaned = (value or '').strip()
        if not normalize_language_code(cleaned):
            raise serializers.ValidationError(
                f"Language '{value}' is not in the supported LingoCast language catalog."
            )
        return cleaned

    def validate(self, attrs):
        subject = attrs.get('subject', getattr(self.instance, 'subject', ''))
        body_template = attrs.get('body_template', getattr(self.instance, 'body_template', ''))

        combined_text = f"{subject} {body_template}"
        invalid_placeholders = validate_template_placeholders(combined_text)
        if invalid_placeholders:
            raise serializers.ValidationError({
                'body_template': f"Unsupported or malformed placeholders: {', '.join(invalid_placeholders)}. "
                                 f"Supported placeholders are: {', '.join(ALLOWED_PLACEHOLDERS.keys())}"
            })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        active_org = getattr(request, 'active_organization', None)
        user = getattr(request, 'user', None)

        return CommunicationTemplate.objects.create(
            organization=active_org,
            created_by=user,
            **validated_data
        )


class TemplatePreviewRequestSerializer(serializers.Serializer):
    subject = serializers.CharField(required=False, allow_blank=True, default='')
    body_template = serializers.CharField(required=True)
    sample_context = serializers.DictField(required=False, default=dict)


class TemplatePreviewResponseSerializer(serializers.Serializer):
    rendered_subject = serializers.CharField()
    rendered_body = serializers.CharField()
    placeholders_used = serializers.ListField(child=serializers.CharField())

