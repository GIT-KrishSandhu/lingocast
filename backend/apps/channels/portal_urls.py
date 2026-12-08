from django.urls import path
from apps.channels.views import (
    RecipientChannelDiscoveryView,
    RecipientSubscriptionListCreateView,
    RecipientUnsubscribeView,
    RecipientInvitationListView,
    RecipientInvitationAcceptView,
    RecipientInvitationDeclineView,
)

urlpatterns = [
    path('channels/', RecipientChannelDiscoveryView.as_view(), name='portal-channels-list'),
    path('subscriptions/', RecipientSubscriptionListCreateView.as_view(), name='portal-subscriptions-list-create'),
    path('subscriptions/<uuid:channel_id>/unsubscribe/', RecipientUnsubscribeView.as_view(), name='portal-subscription-unsubscribe'),
    path('invitations/', RecipientInvitationListView.as_view(), name='portal-invitations-list'),
    path('invitations/accept/', RecipientInvitationAcceptView.as_view(), name='portal-invitation-accept'),
    path('invitations/<uuid:invitation_id>/decline/', RecipientInvitationDeclineView.as_view(), name='portal-invitation-decline'),
]
