from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.campaigns.views import CampaignViewSet
from apps.distributions.views import CampaignDistributionListCreateView
from apps.engagement.views import (
    CampaignFeedbackListView,
    CampaignEngagementListView,
    CampaignAnalyticsView,
)

router = DefaultRouter()
router.register('', CampaignViewSet, basename='campaign')

urlpatterns = [
    path('<uuid:campaign_id>/distributions/', CampaignDistributionListCreateView.as_view(), name='campaign-distributions'),
    path('<uuid:campaign_id>/feedback/', CampaignFeedbackListView.as_view(), name='campaign-feedback'),
    path('<uuid:campaign_id>/engagement/', CampaignEngagementListView.as_view(), name='campaign-engagement'),
    path('<uuid:campaign_id>/analytics/', CampaignAnalyticsView.as_view(), name='campaign-analytics'),
    path('', include(router.urls)),
]

