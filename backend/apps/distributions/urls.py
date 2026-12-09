from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.distributions.views import DistributionJobViewSet
from apps.distributions.webhooks import WhatsAppWebhookView

router = DefaultRouter()
router.register('', DistributionJobViewSet, basename='distribution-job')

urlpatterns = [
    path('webhooks/whatsapp/', WhatsAppWebhookView.as_view(), name='whatsapp-webhook'),
    path('', include(router.urls)),
]
