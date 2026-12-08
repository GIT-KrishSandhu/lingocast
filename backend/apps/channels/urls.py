from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.channels.views import ChannelDirectoryView, PublishingChannelViewSet

router = DefaultRouter()
router.register('publishing', PublishingChannelViewSet, basename='publishing-channel')

urlpatterns = [
    path('', ChannelDirectoryView.as_view(), name='channel-directory'),
    path('', include(router.urls)),
]
