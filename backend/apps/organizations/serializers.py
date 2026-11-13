from rest_framework import serializers
from apps.organizations.models import Organization, OrganizationMembership, StaffRole, MembershipStatus
from apps.authentication.models import StaffUser

class OrganizationSerializer(serializers.ModelSerializer):
    role = serializers.CharField(read_only=True)

    class Meta:
        model = Organization
        fields = ['id', 'name', 'slug', 'status', 'role']

class SelectActiveOrgSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=True)

class StaffMemberDetailsSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source='staff_user.id', read_only=True)
    membership_id = serializers.UUIDField(source='id', read_only=True)
    email = serializers.EmailField(source='staff_user.email', read_only=True)
    full_name = serializers.CharField(source='staff_user.full_name', read_only=True)
    is_active = serializers.BooleanField(source='staff_user.is_active', read_only=True)
    role = serializers.ChoiceField(choices=StaffRole.choices)
    status = serializers.ChoiceField(choices=MembershipStatus.choices)
    created_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = OrganizationMembership
        fields = ['id', 'membership_id', 'email', 'full_name', 'is_active', 'role', 'status', 'created_at']

class ProvisionStaffSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    full_name = serializers.CharField(required=True, max_length=255)
    role = serializers.ChoiceField(choices=StaffRole.choices, default=StaffRole.CAMPAIGN_MANAGER)
    password = serializers.CharField(required=False, write_only=True, default='Password123!')

    def validate_email(self, value):
        return value.lower().strip()

