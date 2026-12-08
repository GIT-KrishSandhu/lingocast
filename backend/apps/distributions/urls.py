from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.distributions.views import DistributionJobViewSet

router = DefaultRouter()
router.register('', DistributionJobViewSet, basename='distribution-job')

urlpatterns = [
    path('', include(router.urls)),
]
