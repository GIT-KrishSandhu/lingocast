from django.contrib import admin
from apps.campaigns.models import Campaign, CampaignSegment, CampaignAssignment, CampaignTemplate, CampaignContent

@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ('title', 'organization', 'campaign_type', 'status', 'starts_at', 'ends_at', 'created_at')
    search_fields = ('title', 'description', 'objectives')
    list_filter = ('organization', 'campaign_type', 'status')

@admin.register(CampaignSegment)
class CampaignSegmentAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'segment')

@admin.register(CampaignAssignment)
class CampaignAssignmentAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'membership', 'created_at')

@admin.register(CampaignTemplate)
class CampaignTemplateAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'template', 'selected_at')

@admin.register(CampaignContent)
class CampaignContentAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'language', 'subject', 'content_status', 'created_at')
    list_filter = ('language', 'content_status')
