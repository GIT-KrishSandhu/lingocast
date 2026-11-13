from django.urls import path
from apps.audience.views import (
    AudienceListCreateView,
    AudienceDetailUpdateView,
    AudienceStatusUpdateView,
    AudienceImportView,
)

urlpatterns = [
    path('', AudienceListCreateView.as_view(), name='audience_list_create'),
    path('import/', AudienceImportView.as_view(), name='audience_import'),
    path('<uuid:id>/', AudienceDetailUpdateView.as_view(), name='audience_detail_update'),
    path('<uuid:id>/status/', AudienceStatusUpdateView.as_view(), name='audience_status_update'),
]

