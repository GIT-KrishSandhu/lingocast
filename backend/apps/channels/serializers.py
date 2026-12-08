from rest_framework import serializers
from apps.channels.models import (
    Channel,
    ChannelSubscription,
    ChannelInvitation,
    ChannelType,
    ChannelVisibility,
    ChannelStatus,
)


class ChannelSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source='organization.name', read_only=True, default=None)

    class Meta:
        model = Channel
        fields = [
            'id',
            'organization',
            'organization_name',
            'channel_type',
            'medium_code',
            'name',
            'description',
            'visibility',
            'status',
            'configuration',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'organization', 'organization_name', 'channel_type', 'created_at', 'updated_at']


class PublishingChannelCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Channel
        fields = ['name', 'description', 'visibility', 'medium_code', 'status', 'configuration']

    def validate_visibility(self, value):
        if value not in (ChannelVisibility.PUBLIC, ChannelVisibility.PRIVATE):
            raise serializers.ValidationError("Visibility must be PUBLIC or PRIVATE.")
        return value


class RecipientChannelSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source='organization.name', read_only=True)
    is_subscribed = serializers.SerializerMethodField()
    subscription_status = serializers.SerializerMethodField()

    class Meta:
        model = Channel
        fields = [
            'id',
            'organization',
            'organization_name',
            'name',
            'description',
            'medium_code',
            'visibility',
            'status',
            'is_subscribed',
            'subscription_status',
            'created_at',
        ]

    def get_is_subscribed(self, obj):
        sub_map = self.context.get('sub_map', {})
        sub = sub_map.get(str(obj.id))
        return bool(sub and sub.status == 'ACTIVE')

    def get_subscription_status(self, obj):
        sub_map = self.context.get('sub_map', {})
        sub = sub_map.get(str(obj.id))
        return sub.status if sub else None


class ChannelSubscriptionSerializer(serializers.ModelSerializer):
    channel_name = serializers.CharField(source='channel.name', read_only=True)
    channel_description = serializers.CharField(source='channel.description', read_only=True)
    channel_visibility = serializers.CharField(source='channel.visibility', read_only=True)
    medium_code = serializers.CharField(source='channel.medium_code', read_only=True)
    organization_name = serializers.CharField(source='channel.organization.name', read_only=True)

    class Meta:
        model = ChannelSubscription
        fields = [
            'id',
            'channel',
            'channel_name',
            'channel_description',
            'channel_visibility',
            'medium_code',
            'organization_name',
            'status',
            'subscribed_at',
            'unsubscribed_at',
        ]
        read_only_fields = fields


class ChannelInvitationSerializer(serializers.ModelSerializer):
    channel_name = serializers.CharField(source='channel.name', read_only=True)
    organization_name = serializers.CharField(source='channel.organization.name', read_only=True)

    class Meta:
        model = ChannelInvitation
        fields = [
            'id',
            'channel',
            'channel_name',
            'organization_name',
            'invitee_email',
            'status',
            'expires_at',
            'accepted_at',
            'created_at',
        ]
        read_only_fields = fields


class CreateChannelInvitationSerializer(serializers.Serializer):
    invitee_email = serializers.EmailField(required=True)
    expires_in_days = serializers.IntegerField(required=False, min_value=1, max_value=90, default=7)
