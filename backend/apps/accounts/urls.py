from django.urls import path
from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    OTPVerifyView,
    ResendOTPView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    ChangePasswordView,
    GoogleOAuthView,
    MeView,
    CustomRefreshTokenView,
)

app_name = 'accounts'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', CustomRefreshTokenView.as_view(), name='token_refresh'),
    path('verify-otp/', OTPVerifyView.as_view(), name='verify_otp'),
    path('resend-otp/', ResendOTPView.as_view(), name='resend_otp'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='password_reset_request'),
    path('password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('change-password/', ChangePasswordView.as_view(), name='change_password'),
    path('google/', GoogleOAuthView.as_view(), name='google_oauth'),
    path('me/', MeView.as_view(), name='me'),
]
