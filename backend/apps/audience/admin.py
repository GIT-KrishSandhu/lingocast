from django.contrib import admin
from apps.audience.models import AudienceRecord

@admin.register(AudienceRecord)
class AudienceRecordAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'preferred_language', 'state', 'city', 'organization', 'is_active')
    search_fields = ('full_name', 'email', 'phone', 'city', 'state')
    list_filter = ('organization', 'preferred_language', 'state', 'gender', 'is_active')

