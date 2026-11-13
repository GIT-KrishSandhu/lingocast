from django.urls import path
from apps.segments.views import (
    SegmentListCreateView,
    SegmentDetailUpdateView,
    SegmentPreviewView,
)

urlpatterns = [
    path('', SegmentListCreateView.as_view(), name='segment_list_create'),
    path('preview/', SegmentPreviewView.as_view(), name='segment_preview'),
    path('<uuid:id>/', SegmentDetailUpdateView.as_view(), name='segment_detail_update'),
]

