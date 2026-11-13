from rest_framework import serializers
from apps.audience.models import AudienceRecord
from apps.authentication.models import Recipient

class AudienceRecordSerializer(serializers.ModelSerializer):
    organization_id = serializers.UUIDField(source='organization.id', read_only=True)
    recipient_email = serializers.EmailField(source='recipient.email', read_only=True)

    class Meta:
        model = AudienceRecord
        fields = [
            'id',
            'organization_id',
            'recipient',
            'recipient_email',
            'full_name',
            'email',
            'phone',
            'age',
            'gender',
            'occupation',
            'preferred_language',
            'state',
            'district',
            'city',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'recipient']

    def validate_email(self, value):
        normalized = value.lower().strip()
        request = self.context.get('request')
        org = getattr(request, 'active_organization', None)

        if org:
            qs = AudienceRecord.objects.filter(organization=org, email=normalized)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError('An audience record with this email already exists in this organization.')
        return normalized

    def create(self, validated_data):
        request = self.context['request']
        org = request.active_organization
        validated_data['organization'] = org

        # Check for recipient link matching verified email
        email = validated_data.get('email', '').lower().strip()
        matching_recipients = Recipient.objects.filter(email=email, is_active=True)
        if matching_recipients.count() == 1:
            validated_data['recipient'] = matching_recipients.first()

        return super().create(validated_data)

class AudienceRecordStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = AudienceRecord
        fields = ['is_active']

