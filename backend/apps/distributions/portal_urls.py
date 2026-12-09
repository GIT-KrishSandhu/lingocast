from django.urls import path
from apps.distributions.portal_views import (
    RecipientPushSubscriptionListCreateView,
    RecipientPushSubscriptionDeactivateByIdView,
    RecipientPushSubscriptionDeactivateByEndpointView,
)

urlpatterns = [
    path('push-subscriptions/', RecipientPushSubscriptionListCreateView.as_view(), name='portal-push-subscriptions'),
    path(
        'push-subscriptions/deactivate/',
        RecipientPushSubscriptionDeactivateByEndpointView.as_view(),
        name='portal-push-subscription-deactivate-endpoint',
    ),
    path(
        'push-subscriptions/<uuid:subscription_id>/',
        RecipientPushSubscriptionDeactivateByIdView.as_view(),
        name='portal-push-subscription-detail',
    ),
]
