from rest_framework import serializers
from apps.authentication.models import StaffUser, Recipient
from apps.organizations.models import OrganizationMembership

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

    def create(self, validated_data):
        password = validated_data.pop('password')
        recipient = Recipient(**validated_data)
        recipient.set_password(password)
        recipient.save()
        return recipient

class StaffUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffUser
        fields = ['id', 'email', 'full_name', 'is_active']

class RecipientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recipient
        fields = ['id', 'email', 'full_name', 'phone', 'preferred_language', 'is_active']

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

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

