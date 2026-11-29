from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.ai.views import AITaskViewSet

router = DefaultRouter()
router.register('', AITaskViewSet, basename='ai-task')

urlpatterns = [
    path('', include(router.urls)),
]

