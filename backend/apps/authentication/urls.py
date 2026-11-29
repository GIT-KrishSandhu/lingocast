from django.urls import path
from rest_framework_simplejwt.views import TokenVerifyView
from apps.authentication.views import (
    LoginView,
    MultiActorTokenRefreshView,
    RecipientRegisterView,
    LogoutView,
    MeView,
)

urlpatterns = [
    path('token/', LoginView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', MultiActorTokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('register/', RecipientRegisterView.as_view(), name='recipient_register'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', MeView.as_view(), name='auth_me'),
]

