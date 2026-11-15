from django.contrib import admin
from apps.organizations.models import Organization, OrganizationMembership

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'status', 'created_at')
    search_fields = ('name', 'slug')
    list_filter = ('status',)

@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    list_display = ('staff_user', 'organization', 'role', 'status', 'created_at')
    search_fields = ('staff_user__email', 'staff_user__full_name', 'organization__name')
    list_filter = ('role', 'status')

