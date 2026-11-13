from django.urls import path
from apps.organizations.views import (
    MyOrganizationsView,
    SelectActiveOrganizationView,
    OrganizationStaffManagementView,
    OrganizationStaffMembershipDetailView,
)

urlpatterns = [
    path('mine/', MyOrganizationsView.as_view(), name='my_organizations'),
    path('active/', SelectActiveOrganizationView.as_view(), name='select_active_organization'),
    path('<uuid:org_id>/staff/', OrganizationStaffManagementView.as_view(), name='organization_staff_management'),
    path('<uuid:org_id>/staff/<uuid:membership_id>/', OrganizationStaffMembershipDetailView.as_view(), name='organization_staff_membership_detail'),
]

