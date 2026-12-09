from django.urls import path

from .views import (ChangePasswordView, CsrfView, LoginVerifyView, LoginView, LogoutView, MeView,
                    PasswordResetConfirmView, PasswordResetRequestView, TwoFactorDisableView, TwoFactorEnableView,
                    TwoFactorSetupView)

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="auth-csrf"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("login/verify/", LoginVerifyView.as_view(), name="auth-login-verify"),
    path("2fa/setup/", TwoFactorSetupView.as_view(), name="auth-2fa-setup"),
    path("2fa/enable/", TwoFactorEnableView.as_view(), name="auth-2fa-enable"),
    path("2fa/disable/", TwoFactorDisableView.as_view(), name="auth-2fa-disable"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
]
