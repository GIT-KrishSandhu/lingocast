from django.urls import path
from apps.engagement.views import (
    RecipientEngagementEventCreateView,
    RecipientFeedbackListCreateView,
    RecipientFeedbackDetailView,
)

urlpatterns = [
    path('engagement/', RecipientEngagementEventCreateView.as_view(), name='portal-engagement-create'),
    path('feedback/', RecipientFeedbackListCreateView.as_view(), name='portal-feedback-list-create'),
    path('feedback/<uuid:feedback_id>/', RecipientFeedbackDetailView.as_view(), name='portal-feedback-detail'),
]
