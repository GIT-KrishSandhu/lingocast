from django.urls import path
from apps.engagement.views import StaffFeedbackAnalyzeView, OrganizationAnalyticsView

urlpatterns = [
    path('analytics/', OrganizationAnalyticsView.as_view(), name='organization-analytics'),
    path('feedback/<uuid:feedback_id>/analyze/', StaffFeedbackAnalyzeView.as_view(), name='staff-feedback-analyze'),
]
