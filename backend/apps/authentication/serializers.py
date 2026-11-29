from rest_framework import serializers
from apps.authentication.models import StaffUser, Recipient
from apps.organizations.models import OrganizationMembership
from apps.core.languages import is_supported_language, normalize_language_code


def _validate_supported_language(value: str) -> str:
    code = normalize_language_code(value)
    if not code:
        raise serializers.ValidationError(
            f"Language '{value}' is not supported. Supported languages include English (en), Hindi (hi), Urdu (ur), and the approved regional catalog."
        )
    return code

class LoginRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)

class RecipientRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = Recipient
        fields = ['id', 'email', 'password', 'full_name', 'phone', 'preferred_language']

    def validate_email(self, value):
        normalized = value.lower().strip()
        if Recipient.objects.filter(email=normalized).exists():
            raise serializers.ValidationError('A recipient account with this email already exists.')
        return normalized

    def validate_preferred_language(self, value):
        return _validate_supported_language(value)

    def create(self, validated_data):
        password = validated_data.pop('password')
        recipient = Recipient(**validated_data)
        recipient.set_password(password)
        recipient.save()
        return recipient

class StaffUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffUser
        fields = ['id', 'email', 'full_name', 'preferred_language', 'is_active']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['preferred_language'] = normalize_language_code(data.get('preferred_language')) or 'en'
        return data

class RecipientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recipient
        fields = ['id', 'email', 'full_name', 'phone', 'preferred_language', 'is_active']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['preferred_language'] = normalize_language_code(data.get('preferred_language')) or 'en'
        return data

class OrganizationMembershipSummarySerializer(serializers.ModelSerializer):
    organization_id = serializers.UUIDField(source='organization.id')
    organization_name = serializers.CharField(source='organization.name')

    class Meta:
        model = OrganizationMembership
        fields = ['organization_id', 'organization_name', 'role', 'status']

class ProfileUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(required=False, max_length=255)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=50)
    preferred_language = serializers.CharField(required=False, max_length=50)

    def validate_preferred_language(self, value):
        return _validate_supported_language(value)

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            if hasattr(instance, attr):
                setattr(instance, attr, value)
        instance.save()
        return instance

