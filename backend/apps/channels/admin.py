from django.contrib import admin
from apps.channels.models import Channel, ChannelSubscription, ChannelInvitation


@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    list_display = ('name', 'channel_type', 'medium_code', 'visibility', 'status', 'organization')
    list_filter = ('channel_type', 'visibility', 'status', 'medium_code')
    search_fields = ('name', 'description')


@admin.register(ChannelSubscription)
class ChannelSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('channel', 'recipient', 'status', 'subscribed_at')
    list_filter = ('status',)


@admin.register(ChannelInvitation)
class ChannelInvitationAdmin(admin.ModelAdmin):
    list_display = ('channel', 'invitee_email', 'status', 'expires_at', 'accepted_at')
    list_filter = ('status',)
    search_fields = ('invitee_email',)
