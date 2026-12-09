from django.urls import path

from . import accounts, views

urlpatterns = [
    path("config/", views.StoreConfigView.as_view()),
    path("categories/", views.CategoryListView.as_view()),
    path("products/", views.ProductListView.as_view()),
    path("products/<str:sku>/", views.ProductDetailView.as_view()),
    path("products/<str:sku>/reviews/", views.ProductReviewsView.as_view()),
    path("account/register/", accounts.RegisterView.as_view()),
    path("account/login/", accounts.LoginView.as_view()),
    path("account/logout/", accounts.LogoutView.as_view()),
    path("account/me/", accounts.MeView.as_view()),
    path("account/orders/", accounts.OrdersView.as_view()),
    path("account/change-password/", accounts.ChangePasswordView.as_view()),
    path("account/password-reset/", accounts.PasswordResetRequestView.as_view()),
    path("account/password-reset/confirm/", accounts.PasswordResetConfirmView.as_view()),
    path("quote/", views.QuoteView.as_view()),
    path("checkout/", views.CheckoutView.as_view()),
    path("checkout/verify/", views.VerifyPaymentView.as_view()),
    path("track/", views.TrackOrderView.as_view()),
    path("paystack/webhook/", views.PaystackWebhookView.as_view()),
]
