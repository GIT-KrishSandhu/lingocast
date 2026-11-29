from django.urls import path
from apps.campaigns.portal_views import (
    RecipientCommunicationsListView,
    RecipientCommunicationMarkReadView,
)

urlpatterns = [
    path('communications/', RecipientCommunicationsListView.as_view(), name='portal-communications-list'),
    path('communications/<uuid:delivery_id>/read/', RecipientCommunicationMarkReadView.as_view(), name='portal-communication-read'),
]

