from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.templates.views import CommunicationTemplateViewSet

router = DefaultRouter()
router.register('', CommunicationTemplateViewSet, basename='template')

urlpatterns = [
    path('', include(router.urls)),
]

