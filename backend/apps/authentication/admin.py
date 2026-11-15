from django.contrib import admin
from apps.authentication.models import StaffUser, Recipient

@admin.register(StaffUser)
class StaffUserAdmin(admin.ModelAdmin):
    list_display = ('email', 'full_name', 'is_active', 'is_staff', 'created_at')
    search_fields = ('email', 'full_name')
    list_filter = ('is_active', 'is_staff')

@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    list_display = ('email', 'full_name', 'phone', 'preferred_language', 'is_active', 'created_at')
    search_fields = ('email', 'full_name', 'phone')
    list_filter = ('preferred_language', 'is_active')

