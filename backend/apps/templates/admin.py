from django.contrib import admin
from apps.templates.models import CommunicationTemplate

@admin.register(CommunicationTemplate)
class CommunicationTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'organization', 'category', 'language', 'is_active', 'created_at')
    search_fields = ('name', 'subject', 'body_template')
    list_filter = ('organization', 'category', 'language', 'is_active')

