from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from apps.authentication.views import MeView

urlpatterns = [
    path('admin/', admin.site.urls),

    # API v1 Endpoints
    path('api/v1/auth/', include('apps.authentication.urls')),
    path('api/v1/me/', MeView.as_view(), name='current_user_profile'),
    path('api/v1/organizations/', include('apps.organizations.urls')),
    path('api/v1/audience/', include('apps.audience.urls')),
    path('api/v1/segments/', include('apps.segments.urls')),
    path('api/v1/campaigns/', include('apps.campaigns.urls')),
    path('api/v1/portal/', include('apps.campaigns.portal_urls')),
    path('api/v1/channels/', include('apps.channels.urls')),
    path('api/v1/distributions/', include('apps.distributions.urls')),
    path('api/v1/engagement/', include('apps.engagement.urls')),
    path('api/v1/templates/', include('apps.templates.urls')),
    path('api/v1/ai-tasks/', include('apps.ai.urls')),

    # OpenAPI Schema & Swagger Docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]
